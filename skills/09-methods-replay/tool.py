def run(d):
    groups={};review=[]
    for raw in d['observations']:
        r=dict(raw)
        if 'json_file' in r:
            actual=read(r['json_file'])
            pointer=r['pointer']
            need(pointer.startswith('/'),'use a JSON Pointer such as /runs/0/batch')
            for part in pointer[1:].split('/'):
                key=part.replace('~1','/').replace('~0','~')
                if isinstance(actual,list):
                    need(re.fullmatch('0|[1-9][0-9]*',key),'invalid array index')
                    actual=actual[int(key)]
                else:actual=actual[key]
            if 'value' in r and (type(actual)!=type(r['value']) or actual!=r['value']):
                review.append([r['run'],r['field'],'transcription differs',r['value'],actual])
            r['value']=actual
            r['location']=r['json_file']+'#'+pointer
            r['source_sha256']=hashlib.sha256(Path(r['json_file']).read_bytes()).hexdigest()
        need(r.get('location'),'missing source')
        groups.setdefault((r['run'],r['field']),[]).append(r)
    rows=[]
    for (run,field),values in groups.items():
        if len({json.dumps([x['value'],x.get('unit')],sort_keys=True) for x in values})>1:review.append([run,field,'conflict'])
        rows.append(dict(run=run,field=field,evidence=values))
        if 'final_config' in d:
            config=read(d['final_config'])
            if field not in config.get(run,{}):
                review.append([run,field,'not in delivered config'])
            elif not any(type(config[run][field])==type(x['value']) and config[run][field]==x['value'] for x in values):
                review.append([run,field,'delivered config has no matching source',config[run][field]])
    for run in sorted(set(d.get('runs',[]))|{x[0] for x in groups}):
        for k in d.get('required',[]):
            if (run,k) not in groups or all(x['value'] is None for x in groups[run,k]):review.append([run,k,'missing'])
    files=[]
    for f in d.get('files',[]):
        p=Path(f)
        if not p.is_file():review.append([f,'missing file']);continue
        with p.open('rb') as h:
            digest=hashlib.sha256()
            for chunk in iter(lambda:h.read(1048576),b''):digest.update(chunk)
        files.append(dict(path=f,sha256=digest.hexdigest()))
    comparisons=[]
    from decimal import Decimal
    for c in d.get('comparisons',[]):
        a,b=map(lambda v:Decimal(str(v)),(c['before'],c['after']))
        need(a.is_finite() and b.is_finite(),'non-finite input')
        if not a:review.append([c['id'],'relative change undefined at zero'])
        comparisons.append(dict(**c,difference=str(b-a),difference_unit='percentage points' if c['unit']=='%' else c['unit'],relative_percent=str((b-a)*100/a) if a else None))
    design=None
    if 'design' in d:
        a=index(d['design']['source']);b=index(d['design']['readback'])
        for row in [*a.values(),*b.values()]:need(isinstance(row.get('settings'),dict) and row['settings'],'missing configuration settings')
        need(a,'empty reference design')
        changed=[dict(id=k,source=a[k]['settings'],readback=b[k]['settings']) for k in sorted(a.keys()&b.keys()) if a[k]['settings']!=b[k]['settings']]
        design=dict(expected=len(a),read=len(b),missing=sorted(a.keys()-b.keys()),extra=sorted(b.keys()-a.keys()),changed=changed)
        if design['missing'] or design['extra'] or changed:review.append(['design','compare configurations',design])
    return dict(matrix=rows,review=review,files=files,comparisons=comparisons,design=design)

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

