"""Extract selected text runs with original page and box preserved."""
import re,sys,json,unicodedata,hashlib
from pathlib import Path
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def normalize(text):
    t=unicodedata.normalize('NFKC',text).replace('\xad','')
    return ' '.join(t.split())
def extract(spec,base):
    f=base/spec['file']
    if f.suffix.lower()!='.pdf':
        for i,paragraph in enumerate(re.split(r'\n\s*\n',f.read_text(encoding='utf-8-sig')),1):
            if paragraph.strip():yield dict(source=f.name,paragraph=i,text=paragraph.strip())
        return
    import fitz
    with fitz.open(f) as doc:
        page=spec.get('page')
        for n in [page] if page else range(1,len(doc)+1):
            if not 1<=n<=len(doc):raise ValueError('use physical page numbers starting at 1')
            for x,y,r,b,raw,idx,k in doc[n-1].get_text('blocks',clip=spec.get('clip')):
                if k or not raw.strip():continue
                yield dict(source=f.name,page=n,block=idx,bbox=[round(x,2),round(y,2),round(r,2),round(b,2)],raw=raw.strip(),text=normalize(raw))
def setup():
    if len(sys.argv)!=3:raise SystemExit('python3 make.py job.json OUTPUT_DIRECTORY')
    job=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    return read(job),job.parent,out
