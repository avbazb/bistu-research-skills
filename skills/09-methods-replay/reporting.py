"""Build a reproducible result from score(row, settings), data and a list of conjunctive rules."""
from pathlib import Path
from decimal import Decimal,ROUND_HALF_UP
import json
from conditions import assessed

def report(config,score):
    settings=config['settings']
    digits=int(settings['digits'])
    rows=config['records']
    if not rows or len({r['id'] for r in rows})!=len(rows):raise ValueError('use unique record IDs')
    results=[]
    for row in rows:
        raw=Decimal(str(score(row,settings)))
        if not raw.is_finite():raise ValueError('expected finite result for '+str(row['id']))
        shown=float(raw.quantize(Decimal(1).scaleb(-digits),rounding=ROUND_HALF_UP))
        detail=assessed(row,config['rules'],shown)
        results.append(dict(id=row['id'],raw_score=shown,unrounded_score=str(raw),eligible=detail['applicable'],
                        reason=detail['reason'],reported_score=detail['reported'],checks=detail['checks']))
    return dict(results=results)

def save_report(score,input_path,output_path):
    data=json.loads(Path(input_path).read_text(encoding='utf8'))
    Path(output_path).write_text(json.dumps(report(data,score),ensure_ascii=False,indent=2)+'\n',encoding='utf8')
