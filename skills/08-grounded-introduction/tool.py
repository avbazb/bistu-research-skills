def normalized_excerpt(text):
    import unicodedata

    text = unicodedata.normalize('NFKC', text)
    text = re.sub(r'(?<=\w)-[ \t]*\r?\n\s*(?=\w)', '', text)
    return ' '.join(text.split())


def quote_on_pdf_page(source, evidence, cache):
    import fitz

    number = evidence.get('page')
    if type(number) is not int or number < 1:
        return False
    key = (source['pdf'], number)
    if key not in cache:
        with fitz.open(source['pdf']) as document:
            cache[key] = [] if number > len(document) else [
                normalized_excerpt(document[number - 1].get_text(sort=order))
                for order in (False, True)
            ]
    quote = normalized_excerpt(evidence.get('quote', ''))
    return bool(quote and any(quote in text for text in cache[key]))


def suggest_pages(source,quote):
    import fitz
    quote=normalized_excerpt(quote)
    if len(quote)<5:return []
    with fitz.open(source['pdf']) as doc:
        return [page.number+1 for page in doc if quote in normalized_excerpt(page.get_text())]


def run(d):
    sources=index(d['sources']);claims=index(d['claims']);review=[];used=set();coverage={}
    pdf_pages = {}
    for k,c in claims.items():
        refs=c.get('support',[])
        if c['kind'] in ('prior','gap','comparison') and not refs:review.append([k,'unsupported'])
        if re.search(r'首次|尚无|填补|所有研究|\b(first|never|all previous|unprecedented)\b',c['text'],re.I):review.append([k,'check search scope'])
        if re.search(r'[\u4e00-\u9fff]',c['text']) and re.search(r'(?:[A-Za-z]+[ ,]+){5}[A-Za-z]+',c['text']):
            review.append([k,'consider moving extended English excerpts to evidence'])
        scopes=set()
        for e in refs:
            s=e['id'];need(s in sources,'unknown source '+s);used.add(s)
            source = sources[s]
            if source.get('pdf'):
                if not quote_on_pdf_page(source, e, pdf_pages) or not e.get('location'):
                    review.append([k, s, 'verify quote and location', e.get('page'), {'matching_pdf_pages':suggest_pages(source,e.get('quote',''))}])
            elif not e.get('quote') or e['quote'] not in source['text'] or not e.get('location'):
                review.append([k, s, 'check passage'])
            scopes.add(sources[s].get('scope'))
            if k not in coverage.setdefault(s,[]):coverage[s].append(k)
        if c['kind']=='comparison' and (len(scopes)!=1 or None in scopes or (len(set(e['id'] for e in refs))<2 and len({arm for e in refs for arm in e.get('arms',[])})<2)):review.append([k,'check comparability'])
        if c['kind']=='gap' and not c.get('boundary'):review.append([k,'bound gap'])
    if 'manuscript' in d:
        paper=Path(d['manuscript']).read_text(encoding='utf-8-sig')
        for k,c in claims.items():
            phrase=c['text'].strip()
            if not phrase or phrase not in paper:
                review.append([k,'claim no longer in manuscript'])
            if c['kind'] in ('plan','proposal') and re.search(r'结果表明|已经证明|首次证明|取得了|we (?:demonstrated|found|showed)',phrase,re.I):
                review.append([k,'check whether planned work has been written as a result'])
            for e in c.get('support',[]):
                marker=e.get('marker')
                if marker and marker not in phrase:review.append([k,e['id'],'citation not attached to claim',marker])
            if c['kind']=='comparison':
                keys=('population','split','metric','budget','protocol')
                for key in keys:
                    values=[e.get('conditions',{}).get(key) for e in c.get('support',[])]
                    if any(v is not None for v in values) and len(set(map(str,values)))>1:
                        review.append([k,'check comparison',key,values])
    return dict(claims=claims,coverage=coverage,unused=sorted(set(sources)-used),review=review)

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

