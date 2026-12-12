"""Write comparisons from original cells. All units and assignments come from the task author."""
from material import *

def pair(ts,s):
    old=cell(ts,s['before']);new=cell(ts,s['after'])
    if old['location']==new['location']:raise ValueError('the pair uses one cell twice, select a distinct before and after cell or use make.py --pairs to find the other table')
    u=old['unit']
    if u!=new['unit']:raise ValueError('align units before comparison')
    x,y=decimal(old['value']),decimal(new['value'])
    if None in (x,y):raise ValueError('missing measurement')
    if old['metric']!=new['metric'] and not s.get('metric'):raise ValueError('name the shared metric for different table axes')
    if not s.get('fixed') or not s.get('from') or not s.get('to'):raise ValueError('name the unchanged conditions and the two settings')
    if s['from']==s['to']:raise ValueError('specify the actual contrast')
    metric=s.get('metric',old['metric'])
    diff=y-x
    a=unitvalue(old['value'],u);b=unitvalue(new['value'],u)
    if u in ('%','％') or (not u and a.endswith('%') and b.endswith('%')):delta_unit='个百分点'
    else:delta_unit=s.get('difference_unit',u)
    sense=s.get('better')
    if sense not in (None,'lower','higher'):raise ValueError('better accepts higher or lower')
    verb='上升' if diff>0 else '下降'
    change=verb+format(abs(diff),'f')+delta_unit if diff else '保持不变'
    sentence=s.get('citation','')+'在'+s['fixed']+'下，'+s['name']+'的'+metric+'从'+s['from']+'时的'+a+'变为'+s['to']+'时的'+b+'，'+change+'。'
    if s.get('template'):
        vals=dict(before=a,after=b,change=change,delta=format(abs(diff),'f')+delta_unit,name=s['name'],metric=metric,citation=s.get('citation',''),fixed=s['fixed'])
        sentence=re.sub(r'[{][{]([a-z]+)[}][}]',lambda x:vals[x[1]],s['template'])
    return dict(text=sentence,metric=metric,name=s['name'],better=sense,before=old,after=new,delta_unit=delta_unit,
        delta=format(diff,'f'),improvement=None if not sense else str(-diff if sense=='lower' else diff),
        conditions=dict(fixed=s['fixed'],reference=s['from'],target=s['to']))

def expand(ts,data):
    built={}
    for item in list(design_pairs(data))+data.get('pairs',[]):
        s={**data.get('common',{}),**item}
        key=s['id']
        if key in built:raise ValueError('use different pair identifiers')
        built[key]=pair(ts,s)
    for comp in data.get('contrasts',[]):
        x,y=[built[k] for k in comp['pairs']]
        if any(x[k]!=y[k] for k in ('metric','better','delta_unit','conditions')) or not x['better']:raise ValueError('compare gains under the same conditions')
        if min(Decimal(r['improvement']) for r in (x,y))<0:raise ValueError('describe opposite directions separately')
        high,low=sorted([x,y],key=lambda q:Decimal(q['improvement']),reverse=True)
        gap=Decimal(high['improvement'])-Decimal(low['improvement'])
        if comp['id'] in built:raise ValueError('duplicate id')
        line=high['name']+' 的改善幅度比 '+low['name']+' 大 '+format(gap,'f')+' '+high['delta_unit']+'。' if gap else x['name']+' 与 '+y['name']+' 的改善幅度相同。'
        built[comp['id']]=dict(text=line,pairs=comp['pairs'],gap=str(gap),unit=high['delta_unit'])
    return built

def design_pairs(data):
    """Expand comparison designs across objects, locations, endpoints, or tasks."""
    for design in data.get('designs',[]):
        fields={k:v for k,v in design.items() if k not in ('id','objects','before','after','templates')}
        for n,ob in enumerate(design['objects'],1):
            name,src,dst=ob[:3]
            def coord(k,val):
                ref=design[k]
                if len(ref)!=3 or ref.count('@')!=1:raise ValueError('use @ at row or column position of the comparison object')
                return [val if x=='@' else x for x in ref]
            conf=dict(fields,id=design['id']+str(n),name=name,before=coord('before',src),after=coord('after',dst))
            if design.get('templates'):conf['template']=design['templates'][n-1]
            yield conf

