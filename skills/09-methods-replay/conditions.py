"""Evaluate the applicability of a model under independent input conditions."""
import argparse
import json
import operator
from decimal import Decimal,InvalidOperation
from pathlib import Path

OPS={'<':operator.lt,'<=':operator.le,'>':operator.gt,'>=':operator.ge,'==':operator.eq}


def number(v):
    try:
        x=Decimal(str(v))
        return x if x.is_finite() else None
    except InvalidOperation:
        return None


def _evaluate(inputs,rules):
    """For a conjunction of numeric rules, return every failed and unresolved condition."""
    if not rules:raise ValueError('supply at least one documented condition')
    details=[]
    failed=[]
    unknown=[]
    for rule in rules:
        key=rule['field']
        op=rule['op']
        limit=number(rule['limit'])
        if op not in OPS or limit is None:raise ValueError('invalid comparison or numeric limit')
        value=number(inputs.get(key))
        if value is None or (rule.get('equality_unknown') and value==limit):
            state='unresolved'
            unknown.append(key)
        elif not OPS[op](value,limit):
            state='outside'
            failed.append(key)
        else:
            state='pass'
        details.append(dict(field=key,value=str(value) if value is not None else None,operator=op,
                            limit=str(limit),state=state))
    return dict(applicable=False if failed else None if unknown else True,
                outside=failed,unresolved=unknown),details


def decide(inputs,rules):
    return _evaluate(inputs,rules)[0]


def assessed(inputs,rules,raw):
    """Create the value and explanation in one pass. The caller supplies the unfiltered result."""
    verdict,checks=_evaluate(inputs,rules)
    parts=[]
    for test in checks:
        status=test['state']
        if status=='pass':continue
        fact=f"{test['field']}={test['value']}, 要求 {test['operator']} {test['limit']}"
        parts.append(fact+('，未满足' if status=='outside' else '，需确认'))
    return dict(**verdict,checks=checks,raw=raw,reported=raw if verdict['applicable'] is True else None,
                reason='。'.join(parts) if parts else '各项条件均满足')


def probes(inputs,rules):
    """Change one field per probe. Use the measurement increment if known."""
    if decide(inputs,rules)['applicable'] is not True:
        raise ValueError('choose an in-range reference row')
    for rule in rules:
        key=rule['field']
        step=number(rule['step'])
        if step is None or step<=0:raise ValueError('supply a positive step in the original unit')
        mark=number(rule['limit'])
        for offset in (-step,Decimal(0),step):
            row=dict(inputs)
            row[key]=str(mark+offset)
            yield dict(field=key,inputs=row,expected=decide(row,rules))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('json',type=Path)
    args=cli.parse_args()
    data=json.loads(args.json.read_bytes(),parse_float=str)
    print(json.dumps(list(probes(data['inputs'],data['rules'])),ensure_ascii=False,indent=2))