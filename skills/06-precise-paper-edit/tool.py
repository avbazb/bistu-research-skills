def align(d):
    src=index(d['source']);dst=index(d['draft']);issues=[];pairs=[]
    token=r'\$[^$\n]+\$|\\(?:cite\w*|ref|eqref)\{[^}]+\}|\[\d[\d, –-]*\]|[+−-]?\d+(?:[.,]\d+)*(?:[eE][+-]?\d+)?(?:\s?[%‰°μµ]|[a-zA-Z]+)?'
    for k in src:
        if k not in dst:issues.append([k,'missing']);continue
        a,b=src[k]['text'],dst[k]['text']
        if not b.strip():issues.append([k,'empty'])
        nums=lambda s:collections.Counter(re.findall(token,s))
        if nums(a)!=nums(b):issues.append([k,'protected',list((nums(a)-nums(b)).elements()),list((nums(b)-nums(a)).elements())])
        elif re.findall(token,a)!=re.findall(token,b):issues.append([k,'verify reassigned values or reordered references'])
        for x,y in d.get('terms',{}).items():
            pattern=r'(?<![A-Za-z0-9_])'+re.escape(x)+r'(?![A-Za-z0-9_])' if x.isascii() and x.isalnum() else re.escape(x)
            count=len(re.findall(pattern,a))
            if count and y not in b:issues.append([k,'term',x,y])
            elif count>1 and b.count(y)+len(re.findall(pattern,b))<count:issues.append([k,'review repeated term',x,y])
        cues=r'\b(?:not|no|only|may|might|could|unless|except|without|associated|caused|significant)\b|未|仅|可能|无显著|相关|导致'
        ca,cb=[re.findall(cues,s.lower()) for s in (a,b)]
        if ca or cb:issues.append([k,'review scope',ca,cb])
        pairs.append(dict(id=k,source=a,draft=b,location=src[k].get('location'),reason=dst[k].get('reason')))
    from language import review_pairs
    issues.extend(review_pairs(pairs))
    issues.extend([k,'extra'] for k in dst if k not in src)
    if list(src)!=list(dst):issues.append(['order or coverage'])
    return dict(aligned=pairs,review=issues,covered=sum(bool(r['draft'].strip()) for r in pairs),expected=len(src))

import difflib
def run(d):
    result=align(d);current=index(d.get('current',d['source']));approve=set(d.get('accept',[]));out=[]
    source=index(d['source'])
    draft=index(d['draft'])
    for r in result['aligned']:
        k=r['id'];a=r['source'];b=r['draft']
        r['edits']=[dict(start=i,end=j,old=a[i:j],new=b[u:v]) for op,i,j,u,v in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if op!='equal']
        r['type']=draft[k].get('type','')
        r['support']=draft[k].get('support',source[k].get('location'))
        if a!=b and not r['type']:result['review'].append([k,'missing edit type'])
        reconstructed=a
        for edit in reversed(r['edits']):
            reconstructed=reconstructed[:edit['start']]+edit['new']+reconstructed[edit['end']:]
        need(reconstructed==b,f'{k}: edits do not reproduce the draft')
        for phrase in re.findall(r'不宜外推|仍需谨慎|不能保证|并不意味着|并不能|不等同于',b):
            result['review'].append([k,'check whether this adds a concrete condition',phrase])
        if a!=b and not r['reason']:result['review'].append([k,'missing reason'])
        if k in approve:
            if not b.strip():result['review'].append([k,'blank replacement blocked']);continue
            if k not in current or current[k]['text']!=a:result['review'].append([k,'manual edit conflict, kept']);continue
            current[k]=dict(current[k],text=b)
    for k in sorted(approve-{v['id'] for v in result['aligned']}):result['review'].append([k,'unknown or unaligned selection'])
    result['selected']=list(current.values())
    result['clean']='\n\n'.join(x['text'] for x in result['selected'])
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

