def run(d):
    import fitz
    if d['pdf']==':demo:':
        doc=fitz.open();p=doc.new_page()
        for x,y,s in [(40,60,'A study of measurement error across two independent groups of instruments'),(330,120,'Right column'),(40,120,'Left column')]:p.insert_text((x,y),s)
    else:doc=fitz.open(d['pdf'])
    with doc:
        pages=[]
        for n in d.get('pages',range(1,len(doc)+1)):
            need(1<=n<=len(doc),'page outside PDF')
            p=doc[n-1];w=p.rect.width
            blocks=[]
            for j,b in enumerate(p.get_text('dict',flags=fitz.TEXTFLAGS_DICT & ~fitz.TEXT_PRESERVE_IMAGES)['blocks']):
                for m,line in enumerate(b.get('lines',[])):
                    x,y,r,z=line['bbox']
                    spans=[dict(text=a['text'],size=round(a['size'],2),flags=a['flags'],box=list(a['bbox'])) for a in line['spans']]
                    s=''.join(a['text'] for a in spans)
                    blocks.append(dict(id=f'p{n}b{j}l{m}',box=[round(a,2) for a in (x,y,r,z)],text=s.strip(),spans=spans,col='L' if r<=w*.53 and x<w*.45 else 'R' if x>=w*.47 else 'span'))
            ordered=[];band=[]
            for a in sorted(blocks,key=lambda a:a['box'][1])+[None]:
                if a and a['col']!='span':band.append(a);continue
                ordered.extend(sorted(band,key=lambda a:(a['col'],a['box'][1])))
                band=[]
                if a:ordered.append(a)
            regions=[]
            for region in d.get('regions',[]):
                if region['page']!=n:continue
                import bisect
                x,y,r,z=region['box'];cuts=region.get('cuts',[])
                need(x<r and y<z and all(a<b for a,b in zip([x]+cuts,cuts+[r])),'invalid region or cuts')
                words=sorted((a for a in p.get_text('words') if x<=(a[0]+a[2])/2<=r and y<=(a[1]+a[3])/2<=z),key=lambda a:((a[1]+a[3])/2,a[0]))
                rows=[];cross=[]
                for a in words:
                    cy=(a[1]+a[3])/2
                    if not rows or cy-rows[-1]['y']>region.get('tolerance',2.5):
                        rows.append(dict(y=round(cy,2),cells=[[] for _ in range(len(cuts)+1)]))
                    if any(a[0]<c<a[2] for c in cuts):cross.append(a[4])
                    rows[-1]['cells'][bisect.bisect(cuts,(a[0]+a[2])/2)].append((a[0],a[4]))
                for row in rows:row['cells']=[' '.join(w for _,w in sorted(cell)) for cell in row['cells']]
                regions.append(dict(id=region['id'],box=region['box'],rows=rows,crossing=cross,word_count=len(words)))
            if d.get('render'):
                dest=Path(d['render']);dest.mkdir(parents=True,exist_ok=True)
                p.get_pixmap(matrix=fitz.Matrix(2,2)).save(str(dest/f'p{n}.png'))
            pages.append(dict(page=n,size=list(p.rect)[2:],blocks=ordered,regions=regions,review='OCR or blank' if not blocks else 'verify order and nontext against page',images=len(p.get_images())))
        return pages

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

