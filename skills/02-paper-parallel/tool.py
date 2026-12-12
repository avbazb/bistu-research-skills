def source_segments(rows):
    files = {}
    segments = {}
    for key, row in index(rows).items():
        if 'text_path' not in row:
            segments[key] = row
            continue
        path = Path(row['text_path']).resolve()
        if path not in files:
            files[path] = path.read_text(encoding='utf-8-sig').splitlines()
        bounds = row.get('lines')
        need(isinstance(bounds, list) and len(bounds) == 2 and all(type(n) is int for n in bounds),
             f'{key}: lines must contain the first and last source line')
        start, end = bounds
        need(1 <= start <= end <= len(files[path]), f'{key}: source line range is outside the file')
        original = '\n'.join(files[path][start - 1:end])
        need(original.strip(), f'{key}: no text in the selected lines')
        if 'text' in row:
            need(' '.join(original.split()) == ' '.join(row['text'].split()),
                 f'{key}: source text differs from the selected file lines')
        location = row.get('location') or f"{row['text_path']}:{start}-{end}"
        segments[key] = dict(row, text=original, location=location)
    return segments


def term_pattern(term):
    term = term.strip()
    words = term.split()
    pattern = r'\s+'.join(re.escape(word) for word in words)
    if re.match(r'[A-Za-z0-9_]', term):
        pattern = r'(?<![A-Za-z0-9_])' + pattern
    if re.search(r'[A-Za-z0-9_]$', term):
        pattern += r'(?![A-Za-z0-9_])'
    return re.compile(pattern, re.IGNORECASE if len(words) > 1 else 0)


def run(d):
    src=source_segments(d['source']);dst=index(d['draft']);issues=[];pairs=[]
    token=r'\$[^$\n]+\$|\\(?:cite\w*|ref|eqref)\{[^}]+\}|\[\d[\d, –-]*\]|[+−-]?\d+(?:[.,]\d+)*(?:[eE][+-]?\d+)?(?:\s?[%‰°μµ]|[a-zA-Z]+)?'
    for k in src:
        if k not in dst:issues.append([k,'missing']);continue
        a,b=src[k]['text'],dst[k]['text']
        if not b.strip():issues.append([k,'empty'])
        nums=lambda s:collections.Counter(re.findall(token,s))
        if nums(a)!=nums(b):issues.append([k,'protected',list((nums(a)-nums(b)).elements()),list((nums(b)-nums(a)).elements())])
        elif re.findall(token,a)!=re.findall(token,b):issues.append([k,'verify reassigned values or reordered references'])
        for x,y in d.get('terms',{}).items():
            if not x.strip() or not y.strip():
                continue
            term = term_pattern(x)
            count = sum(1 for _ in term.finditer(a))
            original = f'(?i:{term.pattern})' if term.flags & re.IGNORECASE else term.pattern
            translated = re.compile(re.escape(y) + r'(?:[ \t]*[（(]\s*' + original + r'\s*[）)])?')
            remaining, uses = translated.subn('', b)
            if count and not uses:
                issues.append([k,'term',x,y])
            elif count > 1 and uses + sum(1 for _ in term.finditer(remaining)) < count:
                issues.append([k,'review repeated term',x,y])
        cues=r'\b(?:not|no|only|may|might|could|unless|except|without|associated|caused|significant)\b|未|仅|可能|无显著|相关|导致'
        ca,cb=[re.findall(cues,s.lower()) for s in (a,b)]
        if ca or cb:issues.append([k,'review scope',ca,cb])
        pairs.append(dict(id=k,source=a,draft=b,location=src[k].get('location'),reason=dst[k].get('reason')))
    from language import review_pairs
    issues.extend(review_pairs(pairs))
    issues.extend([k,'extra'] for k in dst if k not in src)
    if list(src)!=list(dst):issues.append(['order or coverage'])
    return dict(aligned=pairs,review=issues,covered=sum(bool(r['draft'].strip()) for r in pairs),expected=len(src))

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

