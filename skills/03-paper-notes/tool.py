def folded(s):
    import unicodedata
    return ' '.join(unicodedata.normalize('NFKC',s).split())
def _run(d):
    sections=index(d['sections']);notes=index(d['notes']);by={k:[] for k in sections};tags={};review=[]
    for k,r in notes.items():
        s=r['section'];need(s in sections,'unknown section '+s)
        by[s].append(k)
        q=r.get('quote','');text=sections[s]['text']
        if not q.strip():review.append([k,'check excerpt'])
        elif q in text:r['match']='exact'
        elif folded(q) in folded(text):r['match']='normalized'
        else:review.append([k,'check excerpt'])
        for f in ('kind','claim','conditions','location'):
            if not r.get(f):review.append([k,f])
        for t in r.get('tags',[]):tags.setdefault(t,[]).append(k)
    return dict(notes=notes,outline=by,uncovered=[k for k in by if not by[k]],tags=tags,review=review,hits=[v for v in notes.values() if d.get('query','').casefold() in json.dumps(v,ensure_ascii=False).casefold()])

def run(d):
    import unicodedata
    norm=lambda x:re.sub(r'\s+','',unicodedata.normalize('NFKC',x))
    reports=[];issues=[]
    for sec in d['sections']:
        if 'pdf' not in sec:
            reports.append(dict(section=sec['id'],status='input_text_only'))
            continue
        import fitz
        pdf=Path(sec['pdf'])
        with fitz.open(pdf) as doc:
            page=sec['page'];need(isinstance(page,int) and 1<=page<=len(doc),'invalid source page')
            raw=doc[page-1].get_text()
        equal=norm(sec['text'])==norm(raw)
        reports.append(dict(section=sec['id'],pdf=str(pdf),page=page,sha256=hashlib.sha256(pdf.read_bytes()).hexdigest(),status='page_text_matches' if equal else 'page_text_differs'))
        if not equal:issues.append([sec['id'],'section does not match original PDF page'])
        sec=dict(sec);sec['text']=raw
        for j,item in enumerate(d['sections']):
            if item['id']==sec['id']:d['sections'][j]=sec;break
    result=_run(d);result['review']=issues+result['review'];result['source_check']=reports
    return result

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

