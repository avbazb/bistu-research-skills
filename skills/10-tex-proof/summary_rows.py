"""Check whether a printed summary is consistent with the rows selected by the table note."""
from decimal import Decimal as D
import re,json,sys
from pathlib import Path

def summaries(rows,columns):
    start=0
    for idx,row in enumerate(rows):
        m=re.match(r'^(range|mean|average|sum|total|均值|合计|极差)(?:\b|[_ .*]|[a-z]{1,3}$)',row['name'].lower())
        if not m:continue
        block=rows[start:idx]
        start=idx+1
        if not 2<=len(block)<=35:continue
        kind=m[1]
        def compute(values):
            if kind in ('range','极差'):return max(values)-min(values)
            if kind in ('sum','total','合计'):return sum(values)
            return sum(values)/len(values)
        try:
            targets=[D(row['values'][c]) for c in columns]
            data=[[D(r['values'][c]) for c in columns] for r in block]
        except (ValueError,ArithmeticError,KeyError):continue
        options=[]
        for omit in [-1,*range(len(block))]:
            keep=[i for i in range(len(block)) if i!=omit]
            derived=[compute([data[i][j] for i in keep]) for j in range(len(columns))]
            errors=[c for c,t,d in zip(columns,targets,derived) if d!=t]
            if omit==-1 or not errors:
                options.append(dict(included=[block[i]['name'] for i in keep],n=len(keep),
                                    omitted=block[omit]['name'] if omit>=0 else None,unmatched=errors,
                                    computed={c:str(round(d,6)) for c,d in zip(columns,derived)}))
        examples=[]
        if len(options)>1:
            for c in options[0]['unmatched'][:6]:
                examples.append({'column':c,'numbers':[(r['name'],r['values'][c]) for r in block],
                                  'all_rows':options[0]['computed'][c],'reported':row['values'][c]})
        yield dict(summary=row['name'],examples=examples,reported=row['values'],arithmetic_checks=options)

def inspect_tables(path):
    from table_view import scan
    import fitz,unicodedata
    from locate import CAP
    with fitz.open(path) as doc:
        for t in scan(path):
            groups=list(summaries(t['rows'],t['columns']))
            if not groups:continue
            text=unicodedata.normalize('NFKC',doc[t['page']-1].get_text())
            snippets=[' '.join(text[m.start():m.start()+690].split()) for m in CAP.finditer(text) if m[1].casefold() in ('table','表')]
            yield dict(page=t['page'],check_original_note=snippets[:3],summaries=groups)


if __name__=='__main__':
    for filename in sys.argv[1:]:
        print(json.dumps(list(inspect_tables(Path(filename))),ensure_ascii=False))
