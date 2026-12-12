"""Select PDF rows by printed coordinates, or load a quoted CSV. Preserve original strings and positions."""
from pathlib import Path
from decimal import Decimal
import csv,json,sys,re,subprocess,unicodedata,tempfile

def load(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,x):
    p=Path(p)
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')

def bands(page,clip=None):
    import fitz
    area=fitz.Rect(clip) if clip else None
    words=page.get_text('words',clip=area)
    lines=[]
    for w in sorted(words,key=lambda v:v[1]+v[3]):
        y=(w[1]+w[3])/2
        if not lines or y-lines[-1][0]>2.3:lines.append([y,[]])
        lines[-1][1].append(w)
    for y,ws in lines:
        yield round(y,1),sorted(ws,key=lambda w:w[0])

def text(ws):
    return unicodedata.normalize('NFKC',' '.join(w[4] for w in ws))

def box(ws):
    return [round(f(w[j] for w in ws),2) for j,f in enumerate([min,min,max,max])]

def decimal(s):
    s=str(s).replace('−','-').strip().rstrip('%％')
    return Decimal(s) if re.fullmatch(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?',s) else None

def unitvalue(s,u):
    return s if not u or s.endswith(u) else s+u

def rows_from_pdf(path,a):
    import fitz
    columns=a['columns']
    n=a['page']
    with fitz.open(path) as doc:
        if not 1<=n<=len(doc):raise ValueError('physical page outside PDF')
        pg=doc[n-1]
        lines=list(bands(pg,a.get('clip')))
        limits=a.get('boundaries')
        if limits is not None and (len(limits)!=len(columns)+2 or sorted(set(limits))!=limits):
            raise ValueError('boundaries must enclose the label and every column')
        for y,ws in lines:
            if not a.get('y',[-1,1e6])[0]<=y<=a.get('y',[-1,1e6])[1]:continue
            if limits:
                groups=[[w for w in ws if x0<=(w[0]+w[2])/2<x1] for x0,x1 in zip(limits,limits[1:])]
                pre=groups[0];cells=groups[1:]
            else:
                pre=ws[:-len(columns)]
                cells=[[w] for w in ws[-len(columns):]]
            if not pre:continue
            values=[text(c) for c in cells]
            if not limits and not all(decimal(z)!=None or z in ('—','–','-','N/A','NA') for z in values):continue
            if not any(values):continue
            label=text(pre)
            yield dict(name=label,y=y,quote=text([*pre,*[w for c in cells for w in c]]),
                    page=n,box=box(pre),values=dict(zip(columns,values)),
                    boxes={k:box(c) if c else None for k,c in zip(columns,cells)})

def collect(a,base):
    f=Path(a['file'])
    if not f.is_absolute():f=base/f
    columns=a.get('columns')
    if f.suffix.lower() in ('.csv','.txt'):
        with f.open(encoding='utf-8-sig',newline='') as fd:
            src=csv.reader(fd);header=next(src)
            columns=columns or header[1:]
            rows=[]
            for r in src:
                if not r:continue
                if len(r)!=len(columns)+1:raise ValueError('CSV row width differs from header')
                rows.append(dict(name=r[0],quote=' | '.join(r),line=src.line_num,values=dict(zip(columns,r[1:]))))
    else:
        if not columns:raise ValueError('set columns, ordered left to right')
        rows=list(rows_from_pdf(f,a))
    if not columns or any(not x for x in columns) or len(set(columns))!=len(columns):raise ValueError('use unique column paths')
    if not rows:raise ValueError(f"No rows in {a['id']}. Run material.py with PDF and physical page, then narrow clip/y or set boundaries.")
    if a.get('labels'):
        if len(a['labels'])!=len(rows):raise ValueError('one label per selected row')
        for r,alias in zip(rows,a['labels']):r['printed_name']=r['name'];r['name']=alias
    selected=a.get('take',columns)
    for i,r in enumerate(rows,1):
        r['index']=i
        r['source']=f.name
        where='physical page '+str(r['page']) if 'page' in r else 'CSV line '+str(r['line'])
        r['location']=f"{f.name}, {where}, {a.get('table',a['id'])}, row {i} ({r['name']})"
        r['values']={k:r['values'][k] for k in selected}
        if 'boxes' in r:r['boxes']={k:r['boxes'][k] for k in selected}
    return {**{k:v for k,v in a.items() if k!='file'},'file':f.name,'columns':selected,'rows':rows}

def tables(data,base):
    items=[collect(a,base) for a in data['tables']]
    result={t['id']:t for t in items}
    if len(items)!=len(result):raise ValueError('each table needs its own id')
    return result

def row(t,selector):
    if type(selector)==int and 1<=selector<=len(t['rows']):return t['rows'][selector-1]
    matches=[r for r in t['rows'] if r['name']==selector]
    if len(matches)!=1:raise ValueError('choose a unique name or a 1-based row: '+str(selector))
    return matches[0]

def cell(ts,coord):
    key,sel,col=coord
    t=ts[key];r=row(t,sel);value=r['values'][col]
    unit=t.get('units',{}).get(col,t.get('unit',''))
    return dict(value=value,unit=unit,row=r['name'],metric=col,scope=t.get('scope',''),
        source=t['file'],location=r['location']+', '+col,quote=r['quote'],bbox=r.get('boxes',{}).get(col),page=r.get('page'))

def preview(ts):
    for key,t in ts.items():
        print(key,'|',*t['columns'],sep=' ')
        for r in t['rows']:print(r['index'],r['name'],'|',*r['values'].values())

def run_export(tool,doc,out,*args):
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'recipe.json';save(p,doc)
        subprocess.run([sys.executable,'-B','-X','utf8',Path(__file__).with_name(tool),p,out,*args],check=True)

def main():
    import argparse
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('file',type=Path);cli.add_argument('pages',type=int,nargs='*')
    cli.add_argument('--clip',type=float,nargs=4)
    cli.add_argument('--save',type=Path)
    z=cli.parse_args()
    if z.file.suffix.lower()=='.json':
        ts=tables(load(z.file),z.file.parent)
        preview(ts)
        if z.save:save(z.save,ts)
        return
    import fitz
    with fitz.open(z.file) as doc:
        for n in z.pages or range(1,len(doc)+1):
            if not 1<=n<=len(doc):raise ValueError('physical page outside PDF')
            pg=doc[n-1]
            print('page',n,'size',list(pg.rect))
            for y,ws in bands(pg,z.clip):
                if z.pages or re.match(r'(?i)^(?:table|fig(?:ure)?\.?|图|表)\s*[\dIVX]+',text(ws)):
                    print(y,int(ws[0][0]),int(ws[-1][2]),text(ws)[:180])

if __name__=='__main__':main()
