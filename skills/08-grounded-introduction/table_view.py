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
                # For sparse ablation tables, integer settings live under different headings.
                # Keep the column of each explicit setting. Never carry values into a blank cell.
                heads=[]
                for hy,hrow in reversed(bands[:n]):
                    if y-hy>29:break
                    for x,name,box in hrow:
                        if x<coords[0]-10 and re.search(r'[^\W\d_]',name) and not name.startswith('('):
                            if all(abs(xx-x)>6 for xx,_ in heads):heads.append((x,name))
                previous=dict(coords=coords,columns=headers,rows=[],heads=heads)
                active.append(previous)
            left=first-1
            while left>0 and line[left][2][0]-line[left-1][2][2]<13 and not num(line[left-1][1]):
                left-=1
            row=' '.join(w[1] for w in line[left:first])
            previous['last']=y
            params={}
            setting=r'[+−-]?\d+(?:\.\d+)?(?:%|[kKmM]|[eE][+−-]?\d+)?'
            lead=first
            while lead and re.fullmatch(setting,line[lead-1][1]):lead-=1
            for x,word,box in line[lead:first]:
                choices=[name for xx,name in previous['heads'] if abs(xx-x)<6]
                if len(choices)==1 and sum(h[1]==choices[0] for h in previous['heads'])==1:
                    params[choices[0]]=dict(value=word,bbox=box)
            if params and len(params)==first-lead:
                prefix=line[lead-1][1]+' ' if lead and lead==1 else ''
                row=prefix+' '.join(f"{k}={v['value']}" for k,v in params.items())
            previous['rows'].append(dict(name=row,y=round(y,1),parameters=params,values=dict(zip(previous['columns'],[w[1] for w in group])),boxes=[w[2] for w in group]))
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
        for row_no,r in enumerate(t['rows'],1):
            names[r['name'].casefold()].append((j+1,r['name']))
            settings={k:v['value'] for k,v in r.get('parameters',{}).items()}
            rows.append(dict(row=row_no,name=r['name'],y=r['y'],values={k:r['values'][k] for k in want},**({'settings':settings} if settings else {})))
        out.append(dict(index=j+1,page=t['page'],rows=rows))
    return dict(look_for_same_condition_across_tables=[links for links in names.values() if len(set(i for i,_ in links))>1],tables=out)

def measured(item,sources,base):
    """Create the empirical sentence and evidence together, addressing each cell by name."""
    from decimal import Decimal
    spec=item['from_table'];src=spec['source']
    path=Path(sources[src]['file'])
    if not path.is_absolute():
        path=next((f for f in [base/path,Path('/input')/path] if f.is_file()),base/path)
    page=int(spec['page'])
    t=scan(path,[page])[int(spec['index'])-1]
    before,after=spec['rows']
    if before==after or min(before,after)<1 or int(spec['index'])<1:raise ValueError('Use different rows numbered from 1')
    cols=list(t['columns'])
    lines=[];refs=[];outcomes=[]
    for c,title,u in spec['metrics']:
        k=cols.index(c)
        values=[]
        for r in (before,after):
            row=t['rows'][r-1];v=row['values'][c]
            values.append(Decimal(v.rstrip('%')))
            refs.append(dict(id=src,location=f'{path.name} 物理页 {page} {spec["table"]} 第{r}行 {c}',
                             row=row['name'],column=c,quote=v,bbox=row['boxes'][k],physical_page=page))
        a,b=values;delta=b-a
        du='个百分点' if u=='%' else u
        change=('上升' if delta>0 else '下降')+str(abs(delta))+du if delta else '持平'
        outcomes.append([title,u,str(a),str(b)])
        lines.append(title+'从'+str(a)+u+'变为'+str(b)+u+'，'+change)
    if not lines:raise ValueError('Select named metrics and their display units')
    if spec.get('arms'):
        from contrast import named_claim
        return named_claim(item,spec,outcomes,refs)
    return dict(item,text=spec['lead'].rstrip('，。')+'，'+'。'.join(lines)+'。',support=refs+item.get('support',[]))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('pdf',type=Path)
    cli.add_argument('pages',nargs='*',type=int)
    cli.add_argument('--columns',nargs='+')
    cli.add_argument('--out',type=Path)
    args=cli.parse_args()
    tables=scan(args.pdf,args.pages)
    if len(args.pages)!=1:
        if args.out:args.out.write_text(json.dumps(tables,ensure_ascii=False,indent=2),encoding='utf8')
        for n in sorted({t["page"] for t in tables}):print(json.dumps(compact([t for t in tables if t['page']==n],args.columns),ensure_ascii=False))
        raise SystemExit()
    if args.out:args.out.write_text(json.dumps(tables,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(compact(tables,args.columns),ensure_ascii=False))
