"""Translate selected cells into independent records and explicit derivations."""
from material import *

def produce(data,ts,out):
    creator=data['creator']
    docs={r['id']:r for r in data['sources']}
    claims=[];comparisons=[]
    for k,t in ts.items():
        source=t.get('source',t['file'])
        if source not in docs:raise ValueError('sources need entry '+source)
        for j,col in enumerate(t['columns'],1):
            ids=[]
            for r in t['rows']:
                c=cell(ts,[k,r['index'],col])
                if decimal(c['value']) is None:raise ValueError('choose numeric observations with take')
                code=f"{k}_{j}_{r['index']}";ids.append(code)
                scope=t['scope']
                if r.get('printed_name'):scope+=', '+r['printed_name']
                claims.append(dict(id=code,subject=r['name'],relation=col,object=unitvalue(c['value'],c['unit']),
                    reported_value=c['value'],scope=scope,polarity='affirmed',source=source,location=c['location'],
                    quote=c['quote'],creator=creator,kind='observed',bbox=c['bbox']))
            for i,(a,b) in enumerate(t.get('pairs',[]),1):
                left=row(t,a);right=row(t,b)
                u=t.get('units',{}).get(col,t.get('unit',''))
                comparisons.append(dict(id=f'{k}_{j}_diff{i}',order=ids,reference=ids[left['index']-1],
                    target=ids[right['index']-1],creator=creator,scope=t['scope']+' ('+left['name']+' vs '+right['name']+')',
                    unit=t.get('difference_unit','percentage points' if u=='%' else u or 'units'),
                    operation=t.get('operation','change')))
    run_export('export_records.py',dict(sources=list(docs.values()),claims=claims,comparisons=comparisons),out,'--bundle')
    print('observations',len(claims),'derivations',len(comparisons))


if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('python3 make.py recipe.json OUTPUT_DIRECTORY')
    p=Path(sys.argv[1])
    data=load(p)
    out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    produce(data,tables(data,p.parent),out)
