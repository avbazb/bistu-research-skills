import json,sys
from pathlib import Path
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,x):
    with open(p,'x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2)
d=read(sys.argv[2]);qs=d['questions']
if sys.argv[1]=='prepare':
    save('passage.json',{'passage':d['passage'],'prompt':'读一遍后收起原文，用自己的话讲清它说了什么。记录第一处需要回读或猜测的地方。'})
    save('questions.json',{k:v['ask'] for k,v in qs.items()})
    save('response.json',dict(retelling='',hesitation='',answers={k:dict(answer='',anchor='') for k in qs}))
elif sys.argv[1]=='compare':
    r=read(sys.argv[3]);a=r['answers']
    print(json.dumps(dict(retelling=r['retelling'],hesitation=r.get('hesitation'),extra=sorted(set(a)-set(qs)),compare=[dict(id=k,expected=v['expected'],actual=a.get(k),answered=bool(a.get(k,{}).get('answer','').strip()),anchor_found=bool(a.get(k,{}).get('anchor','').strip() and a[k]['anchor'] in d['passage'])) for k,v in qs.items()]),ensure_ascii=False,indent=2))
else:raise ValueError('prepare or compare')
