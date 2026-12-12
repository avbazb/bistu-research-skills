"""Make a graph of measurements, conditions and comparability from cited rows."""
from material import *
from itertools import combinations

def produce(data,ts,out):
    nodes=[];edges=[];queries=[]
    comparisons=[]
    for i,(k,t) in enumerate(ts.items(),1):
        sources=t['file'];scope=t['scope']
        def provenance(r):
            return dict(source_id=sources,location=r['location'],quote=r['quote'])
        def edge(src,dst,kind,value,ev,**kwargs):
            edges.append(dict(id='e'+str(len(edges)+1),**{'from':src,'to':dst},relation=kind,
                value=value,scope=scope,polarity='affirmed',**provenance(ev),**kwargs))
        subjects=[]
        source=f't{i}'
        nodes.append(dict(id=source,name=sources+' / '+t.get('table',k),type='experiment',**provenance(t['rows'][0])))
        for r in t['rows']:
            rid=f"{source}r{r['index']}"
            subjects.append(rid)
            nodes.append(dict(id=rid,name=r['name'],type=t.get('entity','variant'),**provenance(r)))
            for col in t['columns']:
                c=cell(ts,[k,r['index'],col])
                edge(rid,source,col,unitvalue(c['value'],c['unit']),r,metric=col,
                     printed_value=c['value'],unit=c['unit'],bbox=c['bbox'],physical_page=c['page'])
        queries.append(dict(id='values_'+k,term=source,direction='in'))
        for group in t.get('comparable',[]):
            if len(group)<2:raise ValueError('select at least two rows for comparison')
            for a,b in combinations(group,2):
                x,y=row(t,a),row(t,b)
                if x==y:raise ValueError('choose distinct observations')
                for col in t['columns']:
                    c=cell(ts,[k,a,col]);d=cell(ts,[k,b,col])
                    if decimal(c['value']) is None or decimal(d['value']) is None:continue
                    diff=decimal(d['value'])-decimal(c['value'])
                    u='percentage points' if c['unit']=='%' else c['unit']
                    edge(subjects[x['index']-1],subjects[y['index']-1],'comparable',col,x,
                         second_evidence=provenance(y),comparison={'first':c,'second':d,'second_minus_first':str(diff),'unit':u})
                    comparisons.append(dict(left=x['name'],right=y['name'],scope=scope,**edges[-1]['comparison']))
    if comparisons:queries.append(dict(id='within_conditions',relation='comparable'))
    graph=dict(nodes=nodes,edges=edges,queries=queries+data.get('queries',[]))
    run_export('deliver_graph.py',graph,out,'--repeat-import')
    save(out/'comparisons.json',comparisons)
    print('nodes',len(nodes),'edges',len(edges),'comparisons',len(comparisons))


if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('python3 make.py recipe.json OUTPUT_DIRECTORY')
    p=Path(sys.argv[1])
    data=load(p)
    out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    produce(data,tables(data,p.parent),out)
