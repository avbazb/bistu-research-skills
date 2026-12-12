"""Review named pairs against the finished manuscript. Values are in displayed units."""
from decimal import Decimal,InvalidOperation
import argparse,json,re,unicodedata
from pathlib import Path


def number(x):
    num=Decimal(str(x).rstrip('%').replace('−','-'))
    if not num.is_finite():raise ValueError("expected finite number")
    return num


def has_number(s,x):
    values=re.findall(r'(?<![\d.])\d+(?:\.\d+)?',s)
    return any(number(v)==abs(x) for v in values)


def report(data,text=''):
    paper=unicodedata.normalize('NFKC',text).casefold()
    changes=[]
    for rec in data:
        a,b=number(rec['before']),number(rec['after'])
        label=rec['name'].strip()
        if not label:raise ValueError('identify the comparison')
        if rec['better'] not in ('higher','lower'):raise ValueError('higher or lower required')
        gain=b-a if rec['better']=='higher' else a-b
        unit=rec.get('unit','')
        warnings=[]
        if paper:
            pattern=r'(?<![a-z0-9])'+re.escape(label.casefold())+r'(?![a-z0-9])'
            matches=list(re.finditer(pattern,paper))
            if not matches:
                warnings.append('name_absent')
            else:
                passages=[p for p in re.split(r'[。！？\n]',paper) if re.search(pattern,p)]
                if not any(has_number(p,a) and has_number(p,b) for p in passages):
                    warnings.append('check_both_values_near_name')
                if rec.get('show_gain') and not any(has_number(p,gain) for p in passages):
                    warnings.append('check_gain')
        changes.append(dict(name=label,before=str(a),after=str(b),after_minus_before=str(b-a),
                         improvement=str(gain),difference_unit='百分点' if unit in ('%','％') else unit,review=warnings))
    return changes


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data',type=Path)
    parser.add_argument('paper',nargs='?',type=Path)
    args=parser.parse_args()
    raw=json.loads(args.data.read_bytes(),parse_float=str)
    pairs=raw['pairs'] if isinstance(raw,dict) else raw
    print(json.dumps(report(pairs,args.paper.read_text(encoding='utf-8-sig') if args.paper else ''),ensure_ascii=False,indent=2))
