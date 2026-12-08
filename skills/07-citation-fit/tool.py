def run(d):
    refs=index(d['refs']);doi={};arxiv={};titles={};review=[];order=[]
    for k,r in refs.items():
        s=re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',r.get('doi','').strip().lower())
        if s:
            if s in doi:review.append([k,doi[s],'same DOI'])
            doi[s]=k
        ar=str(r.get('arxiv') or r.get('url') or r.get('id',''))
        m=re.search(r'(?:arxiv:|arxiv\.org/(?:abs|pdf)/|^)(\d{4}\.\d{4,5})(?:v\d+)?(?:\.pdf)?/?$',ar,re.I)
        if m:
            code=m[1]
            if code in arxiv:review.append([k,arxiv[code],'compare arXiv versions'])
            arxiv[code]=k
        title=re.sub(r'[\W_]+','',r.get('title','').casefold())
        if title and title in titles:review.append([k,titles[title],'compare versions'])
        if title:titles[title]=k
        for f in ('title','author','year'):
            if not r.get(f):review.append([k,'missing '+f])
    def cite(m):
        ns=[]
        for k in m[1].split(','):
            k=k.strip();need(k in refs,'unknown reference '+k)
            if k not in order:order.append(k)
            if order.index(k)+1 not in ns:ns.append(order.index(k)+1)
        return '['+', '.join(map(str,sorted(ns)))+']'
    text=re.sub(r'\{\{cite:([^{}]+)\}\}',cite,d['text'])
    need('{{cite:' not in text,'invalid marker')
    from decimal import Decimal
    calculations=[]
    for item in d.get('rate_pairs',[]):
        old,new=Decimal(str(item['reference_percent'])),Decimal(str(item['target_percent']))
        need(old.is_finite() and new.is_finite(),'invalid rate')
        delta=new-old
        rel=delta*100/old if old else None
        calculations.append(dict(location=item['location'],target_minus_reference_pp=str(delta),relative_percent=str(rel) if rel is not None else None))
        if 'reported' in item:
            unit=item.get('unit')
            need(unit in ['pp','relative_percent'],'choose pp or relative_percent')
            exact=delta if unit=='pp' else rel
            observed=Decimal(str(item['reported']))
            tolerance=Decimal(str(item.get('tolerance',0)))
            need(tolerance>=0,'negative tolerance')
            if exact is None or abs(exact-observed)>tolerance:review.append([item['location'],'check signed change and unit',unit])
    for m in re.finditer(r'(?:高|低|降低|提高|下降|上升|减少|增加|差|降幅|增幅|lower|higher|decreased|increased)(?:了|约|by|\s|为|约为){0,8}\d+(?:\.\d+)?\s*[%％]',text,re.I):
        review.append(['verify denominator or percentage points',m[0]])
    return dict(text=text,calculations=calculations,number={k:i+1 for i,k in enumerate(order)},ordered=[refs[k] for k in order],uncited=[k for k in refs if k not in order],review=review)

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

