"""Produce searchable row and column notes, per-group statistics and portable queries."""
from material import *

def produce(data,ts,out):
    sections=[];notes=[]
    for key,t in ts.items():
        sections.append(dict(id=key,text='\n'.join(r['quote'] for r in t['rows'])))
        groups=t.get('groups') or [dict(id='all',rows=list(range(1,len(t['rows'])+1)))]
        for g in groups:
            rows=[row(t,id) for id in g['rows']]
            name=g['id']
            if not rows:raise ValueError('select rows in group '+name)
            for col in t['columns']:
                unit=t.get('units',{}).get(col,t.get('unit',''))
                readings=[(r['name'],r['values'][col]) for r in rows]
                summary='，'.join(k+' '+unitvalue(v,unit) for k,v in readings)
                item=dict(id='n'+str(len(notes)+1),section=key,kind='measurement',
                    claim=col+'，'+name+'，'+summary,conditions=t.get('scope') or t.get('table') or key,
                    location=rows[0]['location']+' … '+rows[-1]['location']+', '+col,
                    evidence=[dict(section=key,quote=r['quote'],location=r['location'],bbox=r.get('boxes',{}).get(col)) for r in rows],
                    tags=[name,col],facets={'table':key,'group':name,'column':col},
                    observations=[dict(row=k,value=v,unit=unit) for k,v in readings])
                if g.get('stats'):
                    omitted=[row(t,v)['index'] for v in g.get('exclude',[])]
                    used=[r for r in rows if r['index'] not in omitted]
                    numbers=[decimal(r['values'][col]) for r in used]
                    if not numbers or None in numbers:
                        bad=[(r['index'],r['values'][col]) for r,n in zip(used,numbers) if n is None]
                        raise ValueError(f'{name} / {col}: {bad}. Use take for purely numeric outcomes and put settings in scope. For a change across multiple outcomes, use compare.py --show PDF PAGE and select two original rows, including slash-separated measurements.')
                    if len(set(r['index'] for r in used))!=len(used):raise ValueError('repeated observation')
                    mx,mn=max(numbers),min(numbers)
                    choices={'range':(mx-mn,f'{mx} − {mn}'),'min':(mn,'min'),'max':(mx,'max'),
                             'delta':(numbers[-1]-numbers[0],f'{numbers[-1]} − {numbers[0]}'),
                             'mean':(sum(numbers)/len(numbers),'sum / '+str(len(numbers)))}
                    item['calculation']=[]
                    for op in g['stats']:
                        x,formula=choices[op]
                        u='个百分点' if unit=='%' and op in ('range','delta') else unit
                        item['calculation'].append(dict(operation=op,formula=formula,value=str(x),unit=u,
                          used=[r['name'] for r in used],excluded=[r['name'] for r in rows if r['index'] in omitted],
                          basis=g.get('basis','')))
                        item.setdefault('derived_values',[]).append(str(x))
                    item['kind']='measurement_and_calculation'
                notes.append(item)
    for e in data.get('passages',[]):
        key=e['id'];sections.append(dict(id=key,text=e['quote']))
        notes.append({**e,'section':key,'kind':e.get('kind','interpretation')})
    queries=data.get('queries') or [dict(id=k,where={'table':k}) for k in ts]
    run_export('notebook.py',dict(sections=sections,notes=notes,queries=queries),out)
    print('notes',len(notes),'measurements',sum(len(i.get('observations',[])) for i in notes))


def start(pdf,work,pages):
    import fitz
    work.mkdir(parents=True,exist_ok=True)
    jobs=[];references=[]
    with fitz.open(pdf) as file:
        for n in pages or range(1,len(file)+1):
            page=file[n-1]
            for b in page.get_text('blocks'):
                q=' '.join(b[4].split())
                if len(q)<25 or len(re.findall(r'\d+\.\d+',q))>6:continue
                key='p'+str(n)+'b'+str(b[5])
                references.append(dict(id=key,quote=q,location=f'{pdf.name}, physical page {n}, block {b[5]}',bbox=list(b[:4])))
                if re.match(r'^(?:Table|Fig\.|Figure|表|图)\s*[\dIVX]+',q,re.I):print(key,q[:240])
            for side,area,group in areas(page):
                entry=dict(id='t'+str(len(jobs)+1),file=str(pdf.resolve()),**area)
                if any(re.search('[\uE000-\uF8FF\uFFFD]',k) for k in entry['columns']):continue
                try:table=collect(entry,work)
                except ValueError:continue
                jobs.append(entry)
                print(entry['id'],'physical page',n,side,entry['columns'])
                for r in table['rows']:print(r['index'],r['name'],*r['values'].values())
    save(work/'passages.json',references)
    save(work/'job.json',dict(tables=jobs,passages=[],queries=[]))
    print('Edit job.json. For an interpretation add a passage by ref, claim and conditions. See passages.json.')
    if jobs:
        draft=work/'draft';draft.mkdir(exist_ok=True)
        produce(dict(tables=jobs),tables(dict(tables=jobs),work),draft)

if __name__=='__main__':
    if sys.argv[1:2]==['--start']:
        start(Path(sys.argv[2]),Path(sys.argv[3]),[int(a) for a in sys.argv[4:]])
        sys.exit(0)
    if len(sys.argv)!=3:raise SystemExit('make.py --start PDF WORK [PAGES...]  or  make.py JOB OUTPUT')
    p=Path(sys.argv[1]);data=load(p);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    if any('ref' in q for q in data.get('passages',[])):
        refs={q['id']:q for q in load(p.with_name('passages.json'))}
        for i,q in enumerate(data['passages']):
            if 'ref' in q:
                original=refs[q['ref']]
                data['passages'][i]={**q,'id':q.get('id',q['ref']),'quote':original['quote'],'location':original['location'],'bbox':original['bbox']}
    produce(data,tables(data,p.parent),out)
