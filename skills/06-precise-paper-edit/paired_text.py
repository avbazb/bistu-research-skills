"""Build grouped results with explicit experimental settings and a signed change for each endpoint."""
from decimal import Decimal
import re

def group_text(group):
    if 'groups' in group:return group_summary(group)
    ref,target=group['arms']
    if not ref or not target or ref==target:raise ValueError('name the two actual settings')
    fixed=group['fixed'].strip().rstrip('。')
    if 'endpoints' in group:return mixed(group,ref,target,fixed)
    label=group['metric']
    unit=group['unit']
    diffunit='个百分点' if unit in ('%','％') else group.get('difference_unit',unit)
    better=group.get('better')
    if better not in ('higher','lower',None):raise ValueError('choose higher or lower, or omit better')
    paired=[];bits=[]
    for item in group['rows']:
        name,x,y=item[:3]
        a,b=[Decimal(str(v).rstrip('%％')) for v in (x,y)]
        delta=b-a
        change='上升' if delta>0 else '下降'
        left,right=[str(v).rstrip('%％')+unit for v in (x,y)]
        bits.append(name+' 的'+label+'从 '+left+' 变为 '+right+'，'+(change+' '+format(abs(delta),'f')+' '+diffunit if delta else '保持不变'))
        paired.append(dict(name=name,before=left,after=right,delta=str(delta),unit=diffunit,source=item[3:] or group.get('support',[])))
    if not bits:raise ValueError('choose at least one pair')
    direction={'higher':'（越高越好）','lower':'（越低越好）',None:''}[better] if group.get('show_direction') else ''
    lead=group.get('citation','')+fixed+'。'
    if group.get('ordering'):lead+='按'+ref+'、'+target+'的顺序比较'+label+direction+'，'
    else:lead+='将'+ref+'换为'+target+'后，'
    if group.get('lead'):
        lead=group['lead'].replace('{{from}}',ref).replace('{{to}}',target).replace('{{fixed}}',fixed).replace('{{metric}}',label)
        if not all(k in lead for k in [ref,target,fixed,label]):raise ValueError('lead must name fixed conditions, metric and both arms')
    sentence=lead+bits[0]+''.join('。'+q for q in bits[1:])+'。'
    if direction and not group.get('ordering') and not group.get('lead'):sentence=sentence.replace(label+'从 ',label+direction+'从 ',1)
    extra={}
    if group.get('contrast'):
        if len(paired)!=2 or not better:raise ValueError('contrast requires two objects and a shared direction')
        gains=[Decimal(p['delta'])*(1 if better=='higher' else -1) for p in paired]
        if min(gains)>0:
            high=0 if gains[0]>gains[1] else 1
            gap=abs(gains[1]-gains[0])
            extra.update(gap=str(gap),unit=diffunit)
            sentence+=paired[high]['name']+' 的改善幅度比 '+paired[1-high]['name']+' 大 '+str(gap)+' '+diffunit+'。' if gap else '两者的改善幅度相同。'
        elif min(gains)<0<max(gains):
            sentence+='两者的变化方向相反。'
    if better:
        for row in paired:
            score=Decimal(row['delta'])*(1 if better=='higher' else -1)
            row.update(improvement=str(score),direction='改善' if score>0 else '退步' if score<0 else '持平')
        extra['directions']=[r['direction'] for r in paired]
        if group.get('state_direction'):
            if len(set(extra['directions']))==1:
                sentence+='各对象的'+label+'均'+extra['directions'][0]+'。'
            elif not sentence.endswith('两者的变化方向相反。'):
                sentence+='按'+label+'判断，'+'，'.join(x['name']+x['direction'] for x in paired)+'。'
    sentence=re.sub(r'(?<=[\u4e00-\u9fff]) (?=[\u4e00-\u9fff])','',sentence)
    return dict(text=sentence,readings=paired,conditions=dict(fixed=fixed,reference=ref,target=target),
                metric=label,better=better,support=group.get('support',[]),**extra)

def series(data):
    return {q['id']:group_text(q) for q in data.get('series',[])}

def mixed(group,ref,target,fixed):
    """Keep each endpoint's unit, direction, and aggregation separate."""
    evidence=[];text=[]
    identity=group.get('citation','')+fixed+'。'
    summary=group.get('statistic','')
    if summary:identity+='下列数值为'+summary.rstrip('。')+'。'
    identity+='将'+ref+'换为'+target+'后，'
    for row in group['endpoints']:
        x,y=[Decimal(str(row[v]).rstrip('%％')) for v in ('before','after')]
        delta=y-x
        unit=row['unit']
        scale=row.get('difference_unit','个百分点' if unit in ('%','％') else unit)
        sign='上升' if delta>0 else '下降'
        motion=sign+' '+str(abs(delta))+' '+scale if delta else '保持不变'
        direction=row.get('better',group.get('better'))
        gain={'higher':delta,'lower':-delta,None:None}[direction]
        support=row.get('support') or group.get('support',[])
        text.append(row['name']+' 的'+row['metric']+'从 '+str(x)+unit+' 变为 '+str(y)+unit+'，'+motion+'。')
        evidence.append(dict(**{k:v for k,v in row.items() if k!='support'},delta=str(delta),delta_unit=scale,
                        improvement=None if gain is None else str(gain),support=support))
    if not evidence:raise ValueError('name the measured endpoints')
    result=re.sub(r'(?<=[\u4e00-\u9fff]) (?=[\u4e00-\u9fff])','',identity+''.join(text))
    return dict(text=result,readings=evidence,statistic=summary,conditions=dict(fixed=fixed,reference=ref,target=target),
                support=group.get('support',[]))

def group_summary(group):
    """Describe all arms before computing any author-specified comparisons."""
    from decimal import ROUND_HALF_UP
    arms={};labels=[];refs=[]
    unit=group['unit'];delta_unit=group.get('difference_unit','个百分点' if unit in ('%','％') else unit)
    for obs in group['groups']:
        name=obs['name']
        if name in arms:raise ValueError('group names must distinguish the experimental conditions')
        x=Decimal(str(obs['value']).rstrip('%％'))
        arms[name]=x
        labels.append(name+'（'+obs['condition']+'）为 '+str(x)+unit)
        refs.extend(obs.get('support',[]))
    text=group['fixed'].rstrip('。')+'。按'+group['metric']+'比较，'+'，'.join(labels)+'。'
    diffs=[]
    for spec in group.get('differences',[]):
        a,b=spec['from'],spec['to']
        delta=arms[b]-arms[a]
        change='高' if delta>0 else '低'
        item={'from':a,'to':b,'delta':str(delta),'unit':delta_unit}
        if not delta:text+=a+'与'+b+'相同。'
        else:
            text+=b+'比'+a+change+' '+str(abs(delta))+' '+delta_unit
            if spec.get('relative') and arms[a]>0:
                rate=(delta*100/arms[a]).quantize(Decimal(1).scaleb(-spec.get('digits',1)),rounding=ROUND_HALF_UP)
                item['relative_percent']=str(rate)
                text+='，相对'+a+('增加' if delta>0 else '减少')+'约 '+str(abs(rate))+'%'
            text+='。'
        diffs.append(item)
    return dict(text=text,readings=group['groups'],conditions=group['fixed'],metric=group['metric'],
                comparisons=diffs,support=refs+group.get('support',[]))
