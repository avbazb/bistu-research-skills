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
            previous=next((t for t in reversed(active) if 0<y-t['last']<=42 and len(t['coords'])==len(coords)
                       and all(abs(a-b)<=nearly for a,b in zip(t['coords'],coords))),None)
            if previous is None:
                headers=None
                for header_y,above in reversed(bands[:n]):
                    if y-header_y>26:break
                    candidates=[[w for w in above if abs(w[0]-x)<=nearly] for x in coords]
                    if any(len(items)!=1 for items in candidates):continue
                    titles=[items[0][1] for items in candidates]
                    for pos,x in enumerate(coords):
                        candidates_near=[w for w in above if abs(w[0]-x)<gap*.48]
                        if len(candidates_near)==2 and num(candidates_near[-1][1]) and not num(candidates_near[0][1]):
                            titles[pos]=' '.join(w[1] for w in candidates_near)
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

def cohorts(path,targets,pages=None):
    """Collect vertical runs of adjacent label/value pairs. Keep repeated occurrences."""
    import fitz
    targets=set(targets)
    found=[];design=[]
    role=re.compile(r'(?i)\b(?:control (?:group|arm|specimens?)|untreated|unloaded|unstressed|reference (?:group|arm)|placebo|sham[- ]treated|negative control|without treatment|randomly (?:divided|assigned)|(?:two|three|four|five) (?:treatment )?(?:arms|groups|categories))\b|对照组|参照组|空白组|未处理|随机分组')
    with fitz.open(path) as pdf:
        for page in pdf:
            for block in page.get_text('blocks'):
                line=norm(' '.join(block[4].split()))
                for sentence in re.split(r'(?<=[。！？])|(?<=[.?!])\s+(?=[A-Z])',line):
                    hit=role.search(sentence)
                    if hit:
                        design.append(dict(page=page.number+1,bbox=list(block[:4]),excerpt=sentence[max(0,hit.start()-120):hit.end()+180]))
        for n in pages or range(1,len(pdf)+1):
            columns=[]
            for y,words in lines(pdf[n-1].get_text('words')):
                for left,right in zip(words,words[1:]):
                    x,name,box=left;v,value,box2=right
                    if not re.search(r'[^\d.−+%-]',name) or not re.fullmatch(r'[+−-]?\d+(?:\.\d+)?%?',value):continue
                    if v-x>145:continue
                    group=next((g for g in reversed(columns) if 0<y-g[-1]['y']<=28
                                and abs(g[0]['x']-x)<12 and abs(g[0]['v']-v)<12),None)
                    if group is None:group=[];columns.append(group)
                    group.append(dict(x=x,v=v,y=y,name=name,value=value,boxes=[box,box2]))
            for col in columns:
                hits=sorted({r['name'] for r in col}&targets)
                if not hits:continue
                rows=[dict(name=r['name'],value=r['value'],support=[dict(location=f'{path.name} 物理页 {n}',
                           quote=r['name']+' '+r['value'],boxes=r['boxes'])]) for r in col]
                found.append(dict(page=n,hits=hits,rows=rows))
    occurrences=defaultdict(list)
    for i,c in enumerate(found,1):
        for r in c['rows']:occurrences[r['name']].append([i,c['page'],r['value']])
    shared={name:loc for name,loc in occurrences.items() if name not in targets and len(set(x[0] for x in loc))>1 and all(any(t in found[x[0]-1]['hits'] for x in loc) for t in targets)}
    return dict(study_design=design,shared_names_to_investigate=shared,columns=found)


def fill_group(group,base):
    path=base/group['column_file']
    cols=json.loads(path.read_bytes())['columns']
    for slot in group['groups']:
        if 'column' not in slot:continue
        num=slot['column']
        if not 1<=num<=len(cols):raise ValueError('column numbering begins at 1')
        rows=[r for r in cols[num-1]['rows'] if r['name']==slot['name']]
        if len(rows)!=1:raise ValueError('select one unambiguous column and label')
        if 'value' in slot and str(slot['value'])!=rows[0]['value']:raise ValueError('use the source value')
        slot.update(value=rows[0]['value'],support=rows[0]['support']+slot.get('support',[]))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('pdf',type=Path)
    cli.add_argument('pages',nargs='*',type=int)
    cli.add_argument('--columns',nargs='+')
    cli.add_argument('--out',type=Path)
    cli.add_argument('--peers',nargs='+',help='Find the same label/value columns as these observed group names')
    cli.add_argument('--terms',nargs='+',help='Show the original term, context and printed definitions by page')
    cli.add_argument('--arms',nargs=2,help='Produce a complete pair of rows indexed by printed outcome name')
    args=cli.parse_args()
    if args.arms:
        by_measure=[]
        for table in scan(args.pdf,args.pages):
            matches=[[r for r in table['rows'] if r['name'].casefold()==k.casefold()] for k in args.arms]
            if not all(len(h)==1 for h in matches):continue
            a,b=[h[0] for h in matches]
            row=[]
            for j,col in enumerate(table['columns']):
                row.append(dict(name=col,before=a['values'][col],after=b['values'][col],
                         support=[dict(location=f"{args.pdf.name} 物理页 {table['page']} {col}",quote=r['values'][col],
                                  row=r['name'],bbox=r['boxes'][j]) for r in (a,b)]))
            by_measure.append(dict(page=table['page'],arms=args.arms,endpoints=row))
        if args.out:args.out.write_text(json.dumps(by_measure,ensure_ascii=False,indent=2),encoding='utf8')
        print(json.dumps(by_measure,ensure_ascii=False))
        raise SystemExit()
    if args.terms:
        import fitz
        with fitz.open(args.pdf) as pdf:
            index={term:[] for term in args.terms}
            for n in args.pages or range(1,len(pdf)+1):
                text=' '.join(norm(pdf[n-1].get_text()).split())
                for term in args.terms:
                    for hit in re.finditer(r'(?<![\w-])'+re.escape(norm(term))+r'(?![\w-])',text):
                        sample=text[max(0,hit.start()-110):hit.end()+100]
                        priority=int(bool(re.search(r'(?i)\b(?:means|denotes|abbreviation|short for|stands for|refers to)\b|简称|指的是',sample)))
                        priority+=int(text[max(0,hit.start()-1):hit.start()]=='(')
                        index[term].append((priority,n,sample))
            for term,contexts in index.items():
                print(term,json.dumps([dict(page=n,context=s) for _,n,s in sorted(contexts,key=lambda x:-x[0])[:4]],ensure_ascii=False))
        raise SystemExit()

    if args.peers:
        result=cohorts(args.pdf,args.peers,args.pages)
        if args.out:args.out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
        print(json.dumps(dict(study_design=[(d['page'],d['excerpt']) for d in result['study_design'][:8]],shared_names_to_investigate=result['shared_names_to_investigate'],
            columns=[dict(column=i,page=c['page'],labels=[[r['name'],r['value']] for r in c['rows']]) for i,c in enumerate(result['columns'],1)]),ensure_ascii=False))
        raise SystemExit()
    tables=scan(args.pdf,args.pages)
    if args.out:args.out.write_text(json.dumps(tables,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(compact(tables,args.columns),ensure_ascii=False))
