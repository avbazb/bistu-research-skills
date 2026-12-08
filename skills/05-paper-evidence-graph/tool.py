def run(d):
    nodes=index(d['nodes']);edges=index(d['edges']);aliases={};review=[];hits=[]
    for k,v in nodes.items():
        need(v.get('type') and v.get('location') and v.get('quote'),k+' node evidence')
        for s in [v['name']]+v.get('aliases',[]):
            ids=aliases.setdefault(s.casefold().strip(),[])
            if k not in ids:ids.append(k)
    q=d.get('query',{});term=q.get('term','');ids=[term] if term in nodes else aliases.get(term.casefold().strip(),[])
    need(q.get('direction') in (None,'in','out'),'direction must be in or out')
    if len(ids)>1:review.append(['ambiguous query',term,ids]);ids=[]
    seen={}
    for k,e in edges.items():
        a,b=e['from'],e['to'];need(a in nodes and b in nodes,k+' dangling endpoint')
        for f in ('relation','scope','location','quote','polarity'):need(e.get(f),k+' missing '+f)
        key=(a,e['relation'],b,e['scope'])
        if key in seen:review.append([seen[key],k,'compare polarity and sources'])
        seen[key]=k
        if term and not (a in ids and q.get('direction')!='in' or b in ids and q.get('direction')!='out'):continue
        if any(q[f]!=e[f] for f in ('relation','scope','polarity') if f in q):continue
        hits.append(dict(edge=e,source=nodes[a],target=nodes[b]))
    return dict(nodes=nodes,edges=edges,ambiguous={k:v for k,v in aliases.items() if len(v)>1},review=review,hits=hits)

"""Local work files only. JSON is read as UTF-8, including BOM."""
import sys,json,re,collections,hashlib,subprocess,shutil
from pathlib import Path
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def emit(x):print(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False))
def need(v,msg):
    if not v:raise ValueError(msg)
def index(rows):
    out={}
    for r in rows:
        k=r['id'];need(k and k not in out,'empty or duplicate id '+str(k));out[k]=r
    return out
def check(case,result):
    errors=[]
    if 'case_id' not in case or case.get('case_id')!=result.get('case_id'):errors.append('case_id')
    c=case.get('output_contract')
    keys=c.get('required',list(c.get('properties',c))) if isinstance(c,dict) else c
    if not isinstance(keys,list) or not all(isinstance(k,str) for k in keys):errors.append('inspect contract manually')
    else:errors.extend('missing '+k for k in keys if k not in result)
    emit(dict(top_level_issues=errors,contract=c))
    return bool(errors)
if __name__=='__main__':
    if sys.argv[1]=='check':sys.exit(check(read(sys.argv[2]),read(sys.argv[3])))
    if sys.argv[1]=='inspect':
        c=read(sys.argv[2]);emit({k:c.get(k) for k in ('case_id','output_contract')});sys.exit()
    if sys.argv[1]=='demo':data=read(Path(__file__).with_name('example.json'))
    else:data=read(sys.argv[1])
    emit(run(data))

