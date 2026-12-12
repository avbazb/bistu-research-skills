"""Compile one-line evidence records. The original paragraphs stay in the articles."""
from pathlib import Path

def parse(text):
    docs, links, risks, queries = {}, [], [], []
    study=None
    answers=[]
    errors=[]
    for n, raw in enumerate(text.splitlines(),1):
        if not raw.strip() or raw.lstrip().startswith(('#','~~~','\x60\x60\x60')):
            continue
        tag,*values=[x.strip() for x in raw.strip().strip('|').split('|')]
        tag=tag.upper()
        try:
            if tag=='P':
                sid,file,scope=values
                if sid in docs:raise ValueError(f'duplicate source {sid}')
                study=dict(id=sid,file=file,scope=scope,conditions=[],facts=[],pairs=[],fits=[],entities={})
                docs[sid]=study
            elif tag=='X':
                left,a,h,right,b,t,decision,why=values
                links.append(dict(left=left,a=a,h=h,right=right,b=b,t=t,decision=decision,why=why))
            elif tag=='A':answers.append(' | '.join(values))
            elif tag=='U':risks.append(' | '.join(values))
            elif tag=='Q':
                label,relation,*sid=values
                queries.append(dict(id=label,relation=relation,**({'source_id':sid[0]} if sid else {})))
            elif not study:raise ValueError('first give P|id|file|scope')
            elif tag=='M':
                key,*other=values
                if key not in ('doi','title','authors','license'):raise ValueError('choose doi, title, authors or license')
                study[key]=other if key=='authors' else other[0]
            elif tag=='T':
                name,kind,*aliases=values
                study['entities'][name]=[kind,*aliases]
            elif tag=='C':study['conditions'].extend(values)
            elif tag=='J' and len(values)>=3:study.setdefault('cells',[]).append(values)
            elif tag=='F' and len(values)==3:
                at,name,fact=values
                study['facts'].append([at,name,'文中描述',fact])
            elif tag=='F' and 4<=len(values)<=6:
                study['facts'].append(values)
            elif tag=='D':
                metric,unit,a,left,x,b,right,y=values
                if left==right and x==y and a==b:
                    study['facts'].append([a,left,'报告'+metric,x+('' if unit=='score' else unit)])
                else:
                    study['pairs'].append([metric,unit,[a,left,x],[b,right,y]])
            elif tag=='Z' and len(values) in (6,8):study['fits'].append(values)
            else:raise ValueError(f'unknown record or column count: {tag}, {len(values)} fields after tag')
        except (IndexError,ValueError) as e:
            errors.append(f'line {n} {raw[:78]}: {e}')
    if errors:raise ValueError('Correct all listed lines in one edit:\n'+'\n'.join(errors))
    if not docs:raise ValueError('no P records')
    return dict(papers=list(docs.values()),links=links,uncertainty=risks,queries=queries,answers=answers)
