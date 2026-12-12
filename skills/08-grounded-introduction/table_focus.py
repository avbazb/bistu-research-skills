"""Select ordered groups requested in the question and recover the sign of printed differences."""
from decimal import Decimal,InvalidOperation
from pathlib import Path
import re

def sets_in(text):
    number=r'(?<![\w.])\d+(?:\.\d+)?'
    # A list can be adjacent to a Chinese noun. Require a separator between numerical levels.
    for match in re.finditer(r'(?<![\d.])\d+(?:\.\d+)?(?:\s*[,，、]\s*\d+(?:\.\d+)?){2,}',text):
        values=re.findall(r'\d+(?:\.\d+)?',match[0])
        if len(set(values))==len(values):yield values

def summaries(aligned,question):
    tables={}
    for pid,row in aligned.items():
        key=pid.rsplit('r',1)[0]
        tables.setdefault(key,[]).append((pid,row))
    for table,records in tables.items():
        columns={}
        for pid,row in records:
            for name,info in row['settings'].items():
                columns.setdefault(name,{}).setdefault(info['value'],[]).append((pid,row))
        for selection in sets_in(question):
            for key,groups in columns.items():
                if not all(value in groups for value in selection):continue
                matches=[(v,groups[v]) for v in selection]
                yield '按题目列出的值选取 '+table+' 中的 '+key+' 列。其他行不在这组比较中。'
                for v,items in matches:
                    for pid,row in items:
                        yield pid+' '+key+'='+v+' | '+', '.join(k+'='+c['value'] for k,c in row['metrics'].items())+(' | 多行同值，另按条件区分' if len(items)>1 else '')
        for k,(pid,row) in enumerate(records):
            if k<2 or not re.fullmatch(r'(?:[△Δ∆]|diff(?:erence)?\.?|change|差值|变化量)',row['row'].strip(),re.I):continue
            left,right=records[k-2:k]
            keys=list(row['metrics'])
            if not keys:continue
            try:
                triples=[[Decimal(q['metrics'][col]['value'].strip().rstrip('%').replace('−','-')) for q in (left[1],right[1],row)] for col in keys]
            except (KeyError,InvalidOperation):continue
            if all(x==y for x,y,z in triples):continue
            for sign in (1,-1):
                if all((y-x)*sign==z for x,y,z in triples):
                    a,b=(left,right) if sign==1 else (right,left)
                    yield pid+' 逐列复算原表 '+row['row']+' 行，对应 '+b[1]['row']+' 减 '+a[1]['row']+'（按印刷精度）。'
                    for col,(x,y,z) in zip(keys,triples):
                        if sign<0:x,y=y,x
                        yield f'{col}: {y} - ({x}) = {z}'
                    break

def focus(path,aligned):
    task=Path(path).parent/'task.md'
    text=task.read_text(encoding='utf-8-sig') if task.is_file() else ''
    return list(summaries(aligned,text))
