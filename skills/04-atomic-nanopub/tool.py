def run(d):
    lit=lambda s:json.dumps(s,ensure_ascii=False)
    g=['@prefix np: <http://www.nanopub.org/nschema#> .','@prefix prov: <http://www.w3.org/ns/prov#> .','@prefix d: <http://purl.org/dc/terms/> .','@prefix x: <urn:local:field:> .']
    sources=index(d.get('sources',[]))
    for k,r in index(d['claims']).items():
        for f in ('subject','relation','object','scope','polarity','source','location','quote','creator'):
            need(isinstance(r.get(f),str) and r[f].strip(),k+' missing '+f)
        cited=[r,*r.get('evidence',[])]
        docs={}
        for item in cited:
            if sources:
                key=item['source']
                need(key in sources, f'{k}: unknown source {key}')
                meta=sources[key]
                for field in ('title','authors','year','version'):
                    need(str(meta.get(field) or '').strip(),f'{k}: source {key} missing {field}')
                docs[key]=meta
        if r.get('kind')=='derived':need(str(r.get('derivation') or '').strip(),f'{k}: derived value needs a calculation')
        seed=json.dumps([k,r,docs],sort_keys=True,ensure_ascii=False) if docs else lit([k,sorted(r.items())])
        u='urn:local:np:'+hashlib.sha256(seed.encode()).hexdigest()
        n,a,p,i,h=[f'<{u}{s}>' for s in ('','#assertion','#provenance','#publication','#head')]
        fields=' ; '.join('x:'+f+' '+lit(r[f]) for f in ('subject','relation','object','scope','polarity'))
        if 'kind' in r:
            fields+=' ; x:kind '+lit(r['kind'])
        if 'reported_value' in r:
            value = r['reported_value']
            need(isinstance(value, str) and re.search(r'\d', value),
                 f'{k}: reported_value must be a displayed numeric string')
            need(''.join(value.split()) in ''.join(r['quote'].split()),
                 f'{k}: reported_value must appear in the evidence quote')
            fields += ' ; x:reported_value ' + lit(value)
        g.extend([f'{h} {{ {n} a np:Nanopublication ; np:hasAssertion {a} ; np:hasProvenance {p} ; np:hasPublicationInfo {i} . }}',f'{a} {{ <{u}#claim> {fields} . }}',f'{p} {{ {a} prov:wasDerivedFrom <{u}#evidence> . <{u}#evidence> d:source {lit(r["source"])} ; x:location {lit(r["location"])} ; x:quote {lit(r["quote"])} . }}',f'{i} {{ {n} d:creator {lit(r["creator"])} ; d:identifier {lit(k)} . }}'])
        if r.get('derivation'):
            need(isinstance(r['derivation'],str),'derivation must be a string')
            g[-2]=g[-2][:-1]+f' {a} x:derivation {lit(r["derivation"])} . }}'
        for j,e in enumerate(r.get('evidence',[])):
            need(all(e.get(f) for f in ('source','location','quote')),'incomplete additional evidence')
            v=f'<{u}#extra{j}>'
            g[-2]=g[-2][:-1]+f' {a} prov:wasDerivedFrom {v} . {v} d:source {lit(e["source"])} ; x:location {lit(e["location"])} ; x:quote {lit(e["quote"])} . }}'
        for j,ev in enumerate(cited):
            if not docs:break
            meta=docs[ev['source']]
            ref=f'<{u}#extra{j-1}>' if j else f'<{u}#evidence>'
            work='<urn:local:source:'+hashlib.sha256(json.dumps(meta,sort_keys=True,ensure_ascii=False).encode()).hexdigest()+'>'
            authors=meta['authors'] if isinstance(meta['authors'],list) else [meta['authors']]
            need(authors and all(isinstance(x,str) and x.strip() for x in authors),'empty author list')
            info=f" {ref} d:source {work} . {work} d:title {lit(meta['title'])} ; d:identifier {lit(meta['id'])} ; d:issued {lit(str(meta['year']))} ; x:version {lit(meta['version'])} ; d:creator "+', '.join(map(lit,authors))+' . '
            g[-2]=g[-2][:-1]+info+'}'
    need(d['claims'],'no claims')
    return dict(records=d['claims'],trig='\n'.join(g)+'\n')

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

