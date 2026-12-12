"""Fill the empirical clauses and their evidence from measurements. The research question is supplied by the writer."""
from material import *
from narrate import expand
from compose import compose

def produce(data,ts,out):
    integrate(data,ts,p.parent)
    from paired_text import series
    pairs=expand(ts,data)
    pairs.update(series(data))
    sources={t['file']:dict(id=t['file'],text=t.get('reference',t['file'])) for t in ts.values()}
    sources.update({s['id']:s for s in data.get('sources',[])})
    rows=[]
    for q in data.get('series',[]):
        for ref in q.get('support',[]):sources.setdefault(ref['id'],dict(id=ref['id'],text=ref.get('reference',ref['id'])))
    for i,part in enumerate(data['outline'],1):
        if part.get('pair') in pairs and 'readings' in pairs[part['pair']]:
            ev=pairs[part['pair']]
            row=dict(kind='comparison',text=ev['text'],support=ev['support'],calculation=ev)
        elif 'pair' in part:
            ev=pairs[part['pair']]
            refs=[dict(id=r['source'],quote=r['quote'],location=r['location'],bbox=r['bbox']) for r in (ev['before'],ev['after'])]
            refs+=part.get('support',[])
            row=dict(kind='comparison',text=ev['text'],support=refs,calculation=dict(delta=ev['delta'],unit=ev['delta_unit'],conditions=ev['conditions']))
        else:
            row=dict(part)
            if not row.get('support') and row['kind'] in ('plan','proposal','own','gap'):
                key='writer-'+str(i)
                sources[key]=dict(id=key,text='作者对研究问题的界定或拟议工作')
                row['support']=[dict(id=key,quote=row['text'],location='author outline, item '+str(i))]
        for option in ('detail','short','short_support','optional'):
            if option in part:row[option]=part[option]
        rows.append(dict(**row,id='s'+str(i)) if 'id' not in row else row)
        rows[-1]['paragraph']=part.get('paragraph',False)
    report=compose(dict(claims=rows,sources=list(sources.values()),han_range=data.get('han_range',[0,10000000])),out,None)
    print('characters',report['han'],'measurements',sum(2*len(q['readings']) if 'readings' in q else (2 if 'before' in q else 0) for q in pairs.values()))
    print((out/'intro.md').read_text('utf8'))
def paired(file):
    from locate import brief
    groups={}
    data=brief(file)
    for k,group in enumerate(data.get('same_change_multiple_objects',[]),1):
        items=[]
        for pair in group['pairs']:
            name=re.split(r'\s*(?:\(|\[)',pair['before'])[0].strip()
            items.append(dict(name=name,rows=[pair['before'],pair['after']],values=[pair['before_values'],pair['after_values']],
                pages=[group['page']]*2,axes=[group['change']+' reference',group['change']+' intervention']))
        groups['within'+str(k)]=items
    joined={}
    for q in data.get('cross_table_pairs_verify_conditions',[]):
        a,b=q['first'],q['second']
        key=tuple(a[:3]+b[:3])
        joined.setdefault(key,[]).append(dict(name=q['row'],rows=[q['row']]*2,values=[[a[3]],[b[3]]],pages=[a[1],b[1]],axes=[a[0]+' / '+a[2],b[0]+' / '+b[2]]))
    for k,group in enumerate(joined.values(),1):groups['across'+str(k)]=group
    return groups

def integrate(data,ts,base):
    for q in data.get('experiments',[]):
        file=base/q['file']
        group=paired(file)[q['group']]
        j=int(q.get('column',1))-1
        if j<0:raise ValueError('numeric columns start at 1')
        k=q['id'];col=q['metric']
        common={a:b for a,b in q.items() if a not in ['id','file','group','column','templates']}
        for n,rowdata in enumerate(group,1):
            keys=[]
            for z in [0,1]:
                name=rowdata['rows'][z]
                page=rowdata['pages'][z]
                key=k+'-cell-'+str(n)+'-'+str(z)
                location=f"{file.name}, physical page {page}, {rowdata['axes'][z]}, {name}, {col}"
                values=rowdata['values'][z]
                quote=' '.join([name]+values)
                obs=dict(index=1,name=name,values={col:values[j]},page=page,location=location,quote=quote)
                ts[key]=dict(id=key,rows=[obs],file=file.name,unit=q['unit'],scope=q['fixed'],columns=[col])
                keys.append([key,1,col])
            conf=dict(common,id=k+str(n),name=rowdata['name'],before=keys[0],after=keys[1])
            if n>1:conf['citation']=''
            if q.get('templates'):conf['template']=q['templates'][n-1]
            data.setdefault('pairs',[]).append(conf)

if __name__=='__main__':
    if len(sys.argv)<2 or sys.argv[1]=='--help':
        print('make.py --pairs /input/*.pdf  |  make.py job.json OUTPUT_DIRECTORY. See batch.md for group selection, manual.md for columns.')
        raise SystemExit()
    if sys.argv[1]=='--pairs':
        for arg in sys.argv[2:]:
            f=Path(arg)
            print(f.name,json.dumps(paired(f),ensure_ascii=False))
        raise SystemExit()
    p=Path(sys.argv[1]);data=load(p);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    data.setdefault('tables',[])
    produce(data,tables(data,p.parent),out)
