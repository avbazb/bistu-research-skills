def folded(s):
    import unicodedata
    return ' '.join(unicodedata.normalize('NFKC',s).split())


def query_notes(spec, notes):
    need(isinstance(spec.get('text', ''), str), 'query text must be a string')
    query_text = folded(spec.get('text', '')).casefold()
    filters = spec.get('where', {})
    need(isinstance(filters, dict) and all(isinstance(value, (str, int, float, bool))
                                             for value in filters.values()),
         'query filters must be named scalar values')
    matches = []
    for note in notes:
        fields = note.get('facets', {})
        if not all(key in fields and type(fields[key]) is type(value) and fields[key] == value
                   for key, value in filters.items()):
            continue
        if query_text in folded(json.dumps(note, ensure_ascii=False)).casefold():
            matches.append(note)
    return matches


def quote_match(quote, text):
    if not quote.strip():
        return 'missing'
    if quote in text:
        return 'exact'
    if folded(quote) in folded(text):
        return 'normalized'
    return 'not_found'


def extract_span(terms, text):
    """Retrieve a unique, ordered sequence of exact fragments with original line breaks."""
    need(isinstance(terms,list) and terms and all(isinstance(t,str) and t.strip() for t in terms),
         'find expects a list of literal source fragments')
    lines=text.splitlines()
    joined='';starts=[]
    for n,line in enumerate(lines,1):
        normalized=folded(line)
        if not normalized:continue
        if joined:joined+=' ';starts.append(n)
        joined+=normalized;starts.extend([n]*len(normalized))
    patterns=[]
    for term in terms:
        value=folded(term)
        patterns.append(re.compile((r'(?<![\w])' if value[0].isalnum() else '')+re.escape(value)+
                         (r'(?![\w])' if value[-1].isalnum() else '')))
    spans=set()
    for hit in patterns[0].finditer(joined):
        left=starts[hit.start()];end=hit.end()
        for pattern in patterns[1:]:
            found=pattern.search(joined,end)
            if found is None:break
            end=found.end()
        else:
            right=starts[end-1]
            if right-left<32:spans.add((left,right))
    need(len(spans)==1,f'find {terms} returned {sorted(spans)[:12]} within 32 lines. Add a distinctive row label or split the excerpt.')
    return list(next(iter(spans)))


def resolve_support(support, text):
    if 'find' in support and 'lines' not in support:
        support=dict(support,lines=extract_span(support['find'],text))
    if 'lines' not in support:
        return support, quote_match(support.get('quote',''), text)
    bounds = support['lines']
    need(isinstance(bounds, list) and len(bounds)==2 and all(type(n) is int for n in bounds),
         'evidence lines must contain two line numbers')
    start,end = bounds
    lines = text.splitlines()
    need(1 <= start <= end <= len(lines), f"{support['section']} has lines 1..{len(lines)}, you requested {start}..{end}. Omit lines and use the literal quote, or choose a valid interval from {list(enumerate(lines,1))[-5:]}")
    exact = '\n'.join(lines[start-1:end])
    supplied = support.get('quote','')
    if supplied and folded(supplied) != folded(exact):
        return support, 'line_text_differs'
    return dict(support,quote=exact), 'exact' if exact.strip() else 'missing'


def _run(d):
    sections=index(d['sections']);notes={key:dict(note) for key,note in index(d['notes']).items()}
    by={k:[] for k in sections};tags={};review=[]
    for k,r in notes.items():
        s=r['section'];need(s in sections,'unknown section '+s)
        need(isinstance(r.get('facets', {}), dict), k+' facets must be a named object')
        by[s].append(k)
        if 'lines' in r and 'evidence' not in r:
            r['evidence']=[{'section':s,'lines':r['lines'], 'quote':r.get('quote','')}]
        if 'evidence' in r:
            excerpts = r['evidence']
            need(isinstance(excerpts, list) and excerpts, k+' evidence must list actual excerpts')
            checks = []
            checked_excerpts = []
            for support in excerpts:
                ref = support['section']
                need(ref in sections, k+' unknown evidence section '+ref)
                item, state = resolve_support(support, sections[ref]['text'])
                checked_excerpts.append(item)
                check = dict(section=ref,match=state)
                if 'anchors' in support:
                    anchors = support['anchors']
                    need(isinstance(anchors, list) and all(isinstance(anchor, str) and anchor.strip()
                                                          for anchor in anchors), k+' invalid evidence anchors')
                    excerpt = folded(item.get('quote','')).casefold()
                    check['missing_anchors'] = [anchor for anchor in anchors
                                                if folded(anchor).casefold() not in excerpt]
                    if check['missing_anchors']:
                        review.append([k,'evidence anchors not found in excerpt',ref,check['missing_anchors']])
                checks.append(check)
                if state in ('missing', 'not_found', 'line_text_differs'):
                    review.append([k,'check excerpt',ref])
            r['evidence'] = checked_excerpts
            r['evidence_checks'] = checks
        else:
            state = quote_match(r.get('quote',''), sections[s]['text'])
            if state in ('exact', 'normalized'):
                r['match'] = state
            else:
                review.append([k,'check excerpt'])
        excerpts=' '.join(item.get('quote','') for item in r.get('evidence',[r]))
        decimal_pattern=r'(?<![\d.])\d+\.\d+(?!\d)'
        def decimals(t):
            from decimal import Decimal
            return {Decimal(val) for val in re.findall(decimal_pattern,t)}
        observed=decimals(excerpts)
        required=decimals(r.get('claim',''))
        derived=decimals(' '.join(str(x) for x in r.get('derived_values',[])))
        missing=required-observed-derived
        if missing:
            r['values_to_check']=sorted(map(str,missing))
            review.append([k,'decimals absent from excerpts; cite operands and identify calculated outputs',r['values_to_check']])
        if r.get('derived_values') and not r.get('calculation'):
            review.append([k,'give the calculation behind derived_values'])
        for f in ('kind','claim','conditions','location'):
            if not r.get(f):review.append([k,f])
        for t in r.get('tags',[]):tags.setdefault(t,[]).append(k)
    result = dict(notes=notes,outline=by,uncovered=[k for k in by if not by[k]],tags=tags,review=review,
                  hits=[v for v in notes.values() if d.get('query','').casefold() in
                        json.dumps(v,ensure_ascii=False).casefold()])
    if 'queries' in d:
        result['query_results'] = {key:query_notes(spec, notes.values())
                                   for key,spec in index(d['queries']).items()}
    return result

def run(d):
    from contextlib import ExitStack
    import unicodedata
    norm=lambda x:re.sub(r'\s+','',unicodedata.normalize('NFKC',x))
    reports=[];issues=[]
    sections=[]
    with ExitStack() as open_documents:
        sources={}
        for sec in d['sections']:
            if 'pdf' not in sec:
                reports.append(dict(section=sec['id'],status='input_text_only'))
                sections.append(sec)
                continue
            import fitz
            pdf=Path(sec['pdf'])
            key=pdf.resolve()
            if key not in sources:
                sources[key]=(open_documents.enter_context(fitz.open(pdf)),
                              hashlib.sha256(pdf.read_bytes()).hexdigest())
            doc,digest=sources[key]
            page=sec['page'];need(type(page) is int and 1<=page<=len(doc),'invalid source page')
            raw=doc[page-1].get_text()
            if 'text' not in sec:
                status='loaded_from_pdf'
            elif norm(sec['text'])==norm(raw):
                status='page_text_matches'
            else:
                status='page_text_differs'
                issues.append([sec['id'],'section does not match original PDF page'])
            reports.append(dict(section=sec['id'],pdf=str(pdf),page=page,sha256=digest,status=status))
            sections.append(dict(sec,text=raw))
    result=_run(dict(d,sections=sections));result['review']=issues+result['review'];result['source_check']=reports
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

