def run(d):
    log=Path(d['log']).read_text(encoding='utf8',errors='replace') if 'log' in d else d['text']
    patterns={'error':r'^!|:\d+: |Emergency stop|Fatal error|LaTeX Error|^ERROR -','reference':r'undefined|multiply defined|empty bibliography|not found in database|missing \$ inserted|didn.t find a database','layout':r'(Over|Under)full|Missing character|Font Warning|too large','rerun':r'\brerun\s+(?:to|LaTeX|to get|needed|required|the|for)|rerunfilecheck Warning: File|Label\(s\) may have changed|Please .*run Biber'}
    hits=[]
    lines=log.splitlines()
    for i,s in enumerate(lines):
        for k,pat in patterns.items():
            if re.search(pat,s,re.I):hits.append(dict(kind=k,line=i+1,context=lines[i:i+3]));break
    proof=None
    if d.get('pdf_check'):
        import fitz,unicodedata
        norm=lambda s:' '.join(unicodedata.normalize('NFKC',s).split())
        spec=d['pdf_check']
        with fitz.open(spec['path']) as doc:
            text=norm(' '.join(p.get_text() for p in doc))
            proof=dict(pages=len(doc),page_count_ok=len(doc)==spec.get('pages',len(doc)),missing=[s for s in spec.get('required',[]) if norm(s) not in text],unresolved='??' in text)
    return dict(pdf_check=proof,first_error=next((h for h in hits if h['kind']=='error'),None),issues=hits,output_message=any('Output written on' in s for s in lines))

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

