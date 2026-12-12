"""Write a pair of named experimental conditions and preserve both operand associations."""
from decimal import Decimal
import re

def measurement(x, unit):
    text=str(x).strip()
    if unit=='%':
        text=text.rstrip('%')
    value=Decimal(text)
    if not value.is_finite():
        raise ValueError('Give a finite measurement or discuss missing values in prose.')
    return value

def display_unit(metric,unit):
    # The reference tokenization identifies the population, not a counting unit.
    if re.search(r'困惑度|perplexity|\bPPL\b',metric,re.I):
        return ''
    return unit

def paired_claim(item):
    spec=item['contrast']
    conditions=spec['arms']
    if len(conditions)!=2 or not all(str(c).strip() for c in conditions) or conditions[0]==conditions[1]:
        raise ValueError('arms requires two distinct named conditions, in the same order as the numbers')
    left,right=conditions
    common=spec.get('common','').strip('，。 ')
    citation=spec.get('citation',spec.get('lead','')).strip('，。 ')
    if not citation:raise ValueError('name the source and publication year')
    if not spec['outcomes']:raise ValueError('add at least one result')
    pairs=[]
    for row in spec['outcomes']:
        metric,unit,before,after,*direction=row
        unit=display_unit(metric,unit)
        if unit=='score':unit='分'
        if unit=='%' and re.search(r'(?i)(?<![a-z0-9])(F1|BLEU|ROUGE)(?![a-z0-9])',metric) and not spec.get('explicit_percent'):
            raise ValueError('Use 分 for scores unless the cited table explicitly labels them as percentages.')
        a,b=measurement(before,unit),measurement(after,unit)
        delta=b-a
        du='个百分点' if unit=='%' else unit
        detail=dict(metric=metric,reference=dict(condition=left,value=str(a)),
                    target=dict(condition=right,value=str(b)),unit=unit,
                    target_minus_reference=str(delta),difference_unit=du)
        if direction:
            if direction[0] not in ('higher','lower'):raise ValueError('select higher or lower for the preferred direction')
            detail.update(preferred=direction[0],gain=str(delta if direction[0]=='higher' else -delta))
        pairs.append(detail)
    text=citation+common+'。' if common else citation+'比较了'+left+'和'+right+'。'
    if spec.get('lead'):
        text=spec['lead'].strip('，。 ')+'。'
    for p in pairs:
        v=p['reference']['value']+p['unit']
        w=p['target']['value']+p['unit']
        d=Decimal(p['target_minus_reference'])
        if not d:
            text+=left+'和'+right+'时，'+p['metric']+'均为'+v+'。'
        else:
            verb='升至' if d>0 else '降至'
            delta=('上升' if d>0 else '下降')+str(abs(d))+p['difference_unit']
            text+=p['metric']+'从'+left+'时的'+v+verb+right+'时的'+w+'，'+delta+'。'
    extra=spec.get('additional_results')
    if extra:
        for clause in ([extra] if isinstance(extra,str) else extra):
            clause=clause.strip()
            if clause:
                text+=clause+('' if clause.endswith(('。','！','？','.')) else '。')
    return dict(item,text=text,comparisons=pairs)

def named_claim(item, spec, outcomes, support):
    """Attach human-readable condition names to results recovered from the selected table rows."""
    return paired_claim(dict(item,contrast=dict(spec,outcomes=outcomes),support=support+item.get('support',[])))

def design(item):
    """Express a planned paired analysis with explicit unit, replication unit and decision."""
    spec=item['design']
    fixed=spec['fixed'].strip('，。 ')
    repeat=spec['repeat']
    left,right=spec['arms']
    if left==right:raise ValueError('choose two distinct conditions')
    repeat=repeat.strip('，。 ')
    group=spec.get('group','').strip('，。 ')
    fixed=re.sub(r'^(?:我们拟|计划|拟)?固定','',fixed)
    custom=spec.get('decision','').strip()
    group=re.sub(r'^(?:各|每个|每种|每|不同|预先指定的|预先选定的|多个)+','',group)
    if group:
        count=spec.get('count')
        if count is not None and (type(count)!=int or count<=0):raise ValueError('count describes how many repeat units are planned per group')
        if '种子' in repeat and len(repeat)>5:
            match=re.search(r'((?:至少|最多|不少于|约)?\d+)个(?:预先(?:指定|公布|选定|固定)的)?(?:随机)?种子',repeat)
            if count is None and match:
                count=match[1]
            if match or not re.search(r'\d',repeat):
                repeat='随机种子'
        if len(repeat)>10 or re.search(r'[,，；。]',repeat):
            text=f'我们拟固定{fixed}。按{group}分组，配对方式为{repeat}。每对分别采用“{left}”和“{right}”。'
        else:
            multiplicity=f'相同的{count}个' if count is not None else '同一组'
            if count and not str(count).isdigit():multiplicity=f'{count}个相同的'
            text=f'我们拟固定{fixed}。各{group}共用{multiplicity}{repeat}。每个{group}与每个{repeat}的组合只运行两次，分别采用“{left}”和“{right}”。'
    elif re.search(r'运行|比较|训练|重复|配对|，',repeat):
        text='我们拟固定'+fixed+'。'+repeat+'。每对实验分别采用'+left+'和'+right+'。'
    else:
        repeat=re.sub(r'^(?:每个|每一个|每组|每一组|同一|相同的)','',repeat)
        text='我们拟固定'+fixed+'。每个'+repeat+'对应两次运行，一次采用'+left+'，另一次采用'+right+'。'
    rules=[]
    grouped={}
    for measure,preference,unit in spec['metrics']:
        if preference not in ('higher','lower'):raise ValueError('specify higher or lower')
        minuend,subtrahend=(right,left) if preference=='higher' else (left,right)
        unit=display_unit(measure,unit)
        unit='百分点' if unit=='%' else unit
        grouped.setdefault((minuend,subtrahend,unit),[]).append(measure)
    for (minuend,subtrahend,unit),measurements in grouped.items():
        rules.append('、'.join(measurements)+'用'+minuend+'的值减去'+subtrahend+'的值'+('（'+unit+'）' if unit else ''))
    # A custom decision may define signed raw change instead of positive improvement.
    # Do not impose a second convention on a writer-supplied comparison.
    if custom and not spec.get('criterion') and re.search(r'减去?|之差|相减|[−–]|为负|小于\s*0|低于\s*0|<\s*0',custom):
        labels='、'.join(m[0] for m in spec['metrics'])
        if labels and not all(m[0] in custom for m in spec['metrics']):
            text+='比较指标为'+labels+'。'
    else:
        text+='，'.join(rules)+'。正值表示'+right+'更好。'
    if group and spec.get('criterion')=='all_positive':
        text+=f'仅当所有组中每个{repeat}的各项差值都大于零，才判为每次都有改善。'
    elif group and spec.get('criterion')=='positive_means':
        text+=f'按{group}分别计算每项指标在所有{repeat}上的平均差。只有每个{group}的各项均值都大于零，才算全部改善。另报各次差值。'
    elif spec.get('criterion')=='all_positive':
        text+='仅当所有配对差都为正时，才判为每次均有改善。遇到零值或负值，列出对应条件和两次读数。'
    elif spec.get('criterion')=='positive_means':
        text+='各组配对差的均值均为正时，才判为各组平均表现都提高。另列每组最小差值，以识别个别运行中的持平或下降。'
    else:
        text+=spec['decision'].strip('。 ')+'。'
    return dict(item,text=text)
