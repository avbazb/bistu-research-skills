"""Surface changes in scope, units and claim strength for human review."""
import re
from collections import Counter

CUES = {
    "negative": r"\b(?:no|never|not|neither|without|cannot|unable)\b|没有|未(?:能|见|报告|发现|达到|观察到|显著)|无(?:法|显著)|并非|不(?:是|能|会|可|显著|含)",
    "limited": r"\b(?:only|solely|exclusively|restricted to|limited to)\b|仅|只(?:在|对|有|能|限|用|包含)|限于",
    "uncertain":r"\b(?:could|may|might|suggests?|possibly|appears?|hypothesi[sz]e|conjecture)\b|可能|或许|推测|提示|猜想",
    "association":r"\b(?:associat\w+|correlat\w+)\b|相关|关联",
    "causal":r"\b(?:caus(?:e[ds]?|al)|led to|leads? to|resulted in|prove[sd]?)\b|导致|引起|造成|证明",
    "exception":r"\b(?:unless|except|excluding|apart from)\b|除非|除.{1,30}外|不包括",
    "lower_bound":r"\bat least\b|>=|≥|至少|不低于|不少于",
    "upper_bound":r"\bat most\b|<=|≤|至多|不高于|不超过",
    "universal":r"\b(?:every|all|always|universally)\b|所有|任何|(?<!平)(?<!不)均(?!值|方|匀|衡|分布|线|价|数|质|一化)|全部|总是",
}
QUANTITY = re.compile(r'(?<![0-9.])([+−-]?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)\s*(percentage points?|百分点|个百分点|[%％‰]|°[CF]|[μµmck]?g(?:/[dm]?L)?|[μµmck]?m(?:/s)?|[mun]?s|[μµm]?L|[kMG]?Hz|[kM]?Pa)(?![a-zA-Z])',re.I)


def quantities(text):
    vals=[]
    for n,u in QUANTITY.findall(text):
        unit='pp' if u.lower().startswith('percentage point') or '百分点' in u else u.replace('％','%').replace('µ','μ')
        vals.append((n.replace('−','-'),unit))
    return Counter(vals)


def review_pairs(pairs):
    results=[]
    for row in pairs:
        a,b=row['source'],row['draft']
        for key,pattern in CUES.items():
            old,new=[re.findall(pattern,s,re.I) for s in (a,b)]
            if bool(old)!=bool(new):
                results.append([row['id'],'check meaning',key,old,new])
        x,y=quantities(a),quantities(b)
        if x!=y:
            results.append([row['id'],'check quantity and unit',list((x-y).elements()),list((y-x).elements())])
    return results
