def check_tex_percent(path):
    source = Path(path)
    findings = []
    for number, line in enumerate(source.read_text(encoding='utf-8-sig', errors='replace').splitlines(), 1):
        for match in re.finditer(r'(\\*)%', line):
            if len(match.group(1)) % 2:
                continue
            before, after = line[:match.start()].rstrip(), line[match.end():].lstrip()
            if (before.endswith('(') and after.startswith(')')) or (
                before and before[-1].isdigit() and after and re.match(r'[\w),.;:\\]', after)
            ):
                findings.append({
                    'kind': 'percent_comment',
                    'path': str(source),
                    'line': number,
                    'context': line.strip(),
                    'action': r'If this is a printed percentage, write \% and recompile.',
                })
            break
    return findings


def check_tex_source(path):
    source = Path(path)
    findings = check_tex_percent(source)
    content = source.read_text(encoding='utf-8-sig', errors='replace')
    code = re.sub(r'((?<!\\)(?:\\\\)*)%[^\n]*', r'\1', content)
    for match in re.finditer(r'\\begin\s*\{(equation\*?)\}([\s\S]*?)\\end\s*\{\1\}', code):
        labels = re.findall(r'\\label\s*\{([^{}]+)\}', match[2])
        if len(labels) > 1:
            findings.append({'kind': 'multiple_equation_labels', 'path': str(source),
                             'line': code.count('\n', 0, match.start()) + 1, 'labels': labels,
                             'action': 'Keep one label for this equation and update references to it.'})
    heading=r'\\(?:chapter|section)\*?\s*\{\s*(?:references?|bibliography|参考文献)\s*\}\s*(?:\\label\{[^}]*\}\s*)?\\(?:begin\{thebibliography\}|bibliography\{|printbibliography(?!\[[^]]*heading\s*=\s*none))'
    for item in re.finditer(heading,code,re.I):
        findings.append(dict(kind='duplicate_bibliography_heading',path=str(source),
                             line=code.count('\n',0,item.start())+1,
                             action='Check the bibliography heading in the PDF. Remove duplicate manual headings and update references to them.'))
    return findings


def check_overfull(log):
    findings = []
    for number, line in enumerate(log.splitlines(), 1):
        match = re.search(r'Overfull \\[hv]box \(([\d.]+)pt too (wide|high)\)', line)
        if match:
            findings.append({'kind': 'overflow', 'log_line': number, 'points': float(match[1]),
                             'direction': match[2], 'context': line.strip(),
                             'action': 'Open the resulting PDF and check whether the content is clipped.'})
    return findings


def check_pdf_text(spec):
    import fitz
    from unicodedata import normalize

    def normalized(text):
        return ' '.join(normalize('NFKC', text).split())

    with fitz.open(spec['path']) as document:
        pages = len(document)
        text = normalized(' '.join(page.get_text() for page in document))
    return {
        'pages': pages,
        'page_count_ok': pages == spec.get('pages', pages),
        'missing': [phrase for phrase in spec.get('required', []) if normalized(phrase) not in text],
        'unresolved': '??' in text,
    }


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
        spec=d['pdf_check']
        proof=check_pdf_text(spec)
        if 'entry' in spec:
            compiled = Path(spec['path'])
            receipt = compiled.with_name(compiled.name + '.receipt.json')
            if receipt.is_file():
                saved = json.loads(receipt.read_bytes())
                proof['entry_matches_build'] = saved.get('entry_sha256') == hashlib.sha256(Path(spec['entry']).read_bytes()).hexdigest()
                proof['pdf_matches_build'] = saved.get('pdf_sha256') == hashlib.sha256(compiled.read_bytes()).hexdigest()
            else:
                proof['build_receipt_missing'] = str(receipt)
    paths = d.get('tex', [])
    if isinstance(paths, str):
        paths = [paths]
    review = [finding for path in paths for finding in check_tex_source(path)]
    review.extend(check_overfull(log))
    if proof:
        if not proof['page_count_ok']:
            review.append({'kind': 'page_count', 'pages': proof['pages']})
        for phrase in proof['missing']:
            review.append({'kind': 'missing_pdf_text', 'expected_text': phrase})
        if proof['unresolved']:
            review.append({'kind': 'unresolved_reference'})
        if 'build_receipt_missing' in proof:
            review.append({'kind': 'build_receipt_missing', 'path': proof['build_receipt_missing']})
        if proof.get('entry_matches_build') is False:
            review.append({'kind': 'entry_changed_since_build', 'path': spec['entry']})
        if proof.get('pdf_matches_build') is False:
            review.append({'kind': 'pdf_differs_from_build', 'path': spec['path']})
    return dict(pdf_check=proof,first_error=next((h for h in hits if h['kind']=='error'),None),issues=hits,review=review,output_message=any('Output written on' in s for s in lines))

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

