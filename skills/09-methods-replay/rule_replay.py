"""Re-evaluate named rule sets on one input snapshot. Historical log totals are listed separately."""
from conditions import decide
import json,sys
from pathlib import Path

def audit(records,versions):
    if not records:raise ValueError('supply records for the same snapshot')
    ids=[r['id'] for r in records]
    if len(set(ids))!=len(records):raise ValueError('IDs must be unique')
    summary={}
    for name,version in versions.items():
        results={r['id']:decide(r,version['rules']) for r in records}
        accepted=[i for i in ids if results[i]['applicable'] is True]
        unknown=[i for i in ids if results[i]['applicable'] is None]
        total=version.get('log_count')
        summary[name]=dict(ids_accepted=accepted,ids_unresolved=unknown,accepted_count=len(accepted),
                           historical_log_count=total,count_difference=None if total is None or unknown else len(accepted)-total,
                           by_record=results)
    return summary

if __name__=='__main__':
    obj=json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))
    print(json.dumps(audit(obj['records'],obj['versions']),ensure_ascii=False,indent=2))
