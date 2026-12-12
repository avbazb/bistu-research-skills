"""Derive a signed change from the ordered source observations, retaining evidence for both operands."""
from decimal import Decimal
import argparse, json
from pathlib import Path


def derive(claims, spec):
    ref,target=spec['reference'],spec['target']
    ids=spec['order']
    if not ids or len(set(ids))!=len(ids): raise ValueError('provide the unique row IDs in source order')
    by_id={item['id']:item for item in claims}
    if len(by_id)!=len(claims) or any(k not in by_id for k in ids):raise ValueError('unknown or repeated row ID')
    if target=='last':target=ids[-1]
    if target not in ids:raise ValueError('target missing from ordered rows')
    if ref=='previous':
        j=ids.index(target)
        if not j:raise ValueError('no preceding row')
        ref=ids[j-1]
    if ref not in ids or ref==target:raise ValueError('invalid reference row')
    a,b=by_id[ref],by_id[target]
    if a['relation']!=b['relation'] or a['source']!=b['source']:raise ValueError('select a single source and metric')
    def as_number(row):
        val=row.get('reported_value',row['object']).strip()
        import re
        if not re.search(r'(?<![\d.−+-])'+re.escape(val)+r'(?!\d|\.\d)',row['quote']):
            raise ValueError('observation missing from source quote: '+row['id'])
        x=Decimal(val.rstrip('%').replace('−','-'))
        if not x.is_finite():raise ValueError('invalid observation')
        return x, val.endswith('%')
    (before,p1),(after,p2)=map(as_number,[a,b])
    if p1!=p2:raise ValueError('inconsistent operand units')
    out=spec['unit']
    if not out.strip():raise ValueError('give a difference unit')
    mode=spec.get('operation','change')
    if mode not in ('change','reduction'):raise ValueError('use change or reduction')
    if spec.get("match"):
        for key in spec["match"]:
            ca,cb=a.get('conditions',{}),b.get('conditions',{})
            if not isinstance(ca,dict) or not isinstance(cb,dict) or key not in ca or key not in cb or ca[key]!=cb[key]:
                raise ValueError('no common value for '+key)
    left,right=(target,ref) if mode=='change' else (ref,target)
    x,y=(after,before) if mode=='change' else (before,after)
    if out.strip() in ('%','％') and p1:raise ValueError('use percentage points for an absolute difference of percentages')
    relation=' reduction vs ' if mode=='reduction' else ' difference vs '
    evidence=lambda item:{k:item[k] for k in ('source','location','quote')}
    return dict(id=spec['id'],kind='derived',subject=b['subject'],relation=b['relation']+relation+a['subject'],
                object=f'{x-y:+f} {out}',scope=spec['scope'],polarity='affirmed',
                creator=spec['creator'],derivation=f"{left} ({x}) − {right} ({y}) = {x-y:+f} {out}",
                **evidence(b),evidence=[evidence(a)])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path);parser.add_argument('destination',type=Path)
    a=parser.parse_args()
    if a.input.resolve()==a.destination.resolve():parser.error('use a new output file')
    data=json.loads(a.input.read_bytes())
    extra=[derive(data['claims'],s) for s in data['comparisons']]
    rows=data['claims']+extra
    if len(set(r['id'] for r in rows))!=len(rows):parser.error('repeated claim ID')
    data['claims']=rows
    a.destination.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    for row in extra:print(row['derivation'])
