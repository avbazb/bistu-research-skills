"""Map column headings to aligned PDF word centres and find repeated rows. Read-only."""
import argparse
import json
import re
import unicodedata
from pathlib import Path
from collections import defaultdict

def norm(s):
    return unicodedata.normalize('NFKC',s).strip()

def num(s):
    return bool(re.fullmatch(r'[+−-]?(?:\d+\.\d+|\d+(?:\.\d+)?%)',s))

def lines(words):
    result=[]
    for w in sorted(words,key=lambda w:(w[1]+w[3])/2):
        y=(w[1]+w[3])/2
        if not result or y-result[-1][0]>2.25:result.append((y,[]))
        result[-1][1].append(((w[0]+w[2])/2,norm(w[4]),list(map(lambda u:round(u,2),w[:4]))))
    return [(y,sorted(line)) for y,line in result]

def find_tables(words):
    bands=lines(words)
    active=[]
    for n,(y,line) in enumerate(bands):
        j=0
        while j<len(line):
            if not num(line[j][1]):
                j+=1
                continue
            first=j
            while j<len(line) and num(line[j][1]):j+=1
            group=line[first:j]
            if len(group)<2 or first==0:continue
            coords=[c[0] for c in group]
            gap=min(b-a for a,b in zip(coords,coords[1:]))
            if gap<8:continue
            nearly=min(10,gap*.32)
            previous=next((t for t in reversed(active) if 0<y-t['last']<=30 and len(t['coords'])==len(coords)
                       and all(abs(a-b)<=nearly for a,b in zip(t['coords'],coords))),None)
            if previous is None:
                headers=None
                for header_y,above in reversed(bands[:n]):
                    if y-header_y>26:break
                    candidates=[[w for w in above if abs(w[0]-x)<=nearly] for x in coords]
                    if any(len(items)!=1 for items in candidates):continue
                    titles=[items[0][1] for items in candidates]
                    if any(num(h) for h in titles) or len(set(titles))!=len(titles):continue
                    headers=titles
                    break
                if not headers:continue
                previous=dict(coords=coords,columns=headers,rows=[])
                active.append(previous)
            left=first-1
            while left>0 and line[left][2][0]-line[left-1][2][2]<13 and not num(line[left-1][1]):
                left-=1
            row=' '.join(w[1] for w in line[left:first])
            previous['last']=y
            previous['rows'].append(dict(name=row,y=round(y,1),values=dict(zip(previous['columns'],[w[1] for w in group])),boxes=[w[2] for w in group]))
    return [dict(columns=t['columns'],rows=t['rows']) for t in active if len(t['rows'])>=2]

def scan(path,pages=None):
    import fitz
    tables=[]
    with fitz.open(path) as doc:
        for n in pages or range(1,len(doc)+1):
            if not 1<=n<=len(doc):raise ValueError('page outside document')
            for t in find_tables(doc[n-1].get_text('words')):
                tables.append(dict(page=n,**t))
    return tables

def compact(tables,columns=None):
    names=defaultdict(list)
    out=[]
    for j,t in enumerate(tables):
        want=t['columns'] if not columns else [c for c in t['columns'] if c in columns]
        if not want:continue
        rows=[]
        for r in t['rows']:
            names[r['name'].casefold()].append((j+1,r['name']))
            rows.append(dict(name=r['name'],y=r['y'],values={k:r['values'][k] for k in want}))
        out.append(dict(index=j+1,page=t['page'],rows=rows))
    return dict(look_for_same_condition_across_tables=[links for links in names.values() if len(set(i for i,_ in links))>1],tables=out)

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('pdf',type=Path)
    cli.add_argument('pages',nargs='*',type=int)
    cli.add_argument('--columns',nargs='+')
    cli.add_argument('--out',type=Path)
    args=cli.parse_args()
    tables=scan(args.pdf,args.pages)
    if args.out:args.out.write_text(json.dumps(tables,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(compact(tables,args.columns),ensure_ascii=False))
