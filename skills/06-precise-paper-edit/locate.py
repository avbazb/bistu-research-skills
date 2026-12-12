"""Find numbered tables and figures by their captions in original PDFs."""
from pathlib import Path
import json,re,sys,unicodedata
from functools import lru_cache

# Arabic, appendix and Roman labels. Do not consume the first letter of ordinary prose.
ROMAN=r'(?=[MDCLXVI])M{0,3}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})'
TAG=r'(?<![a-z])(Table|Fig(?:ure)?\.?|表|图)[ \t]*([A-Z]?\d+(?:\.\d+)*|'+ROMAN+r')(?![A-Z0-9])'
CAP=re.compile(r'(?im)^[ \t]*'+TAG+r'(?=[ \t]*(?:[:：.。]|$))')
LABEL=re.compile(r'(?i)'+TAG)
PAGE=re.compile(r'(?i)(?:PDF[\s:：]*(?:pp?\.?|pages?|物理页|第)?|物理页(?:码)?\s*[:：]?|physical page)\s*(\d+)(?:\s*[-–至]\s*(\d+))?')


def key(m):
    return ('Table' if m[1].lower() in ('table','表') else 'Figure')+' '+m[2].upper()


def margins(page):
    """Print visible candidate labels, leaving uncertain numbering to the reader."""
    labels=[]
    height=page.cropbox.height
    info=page.get_text('dict',flags=0)
    for block in info['blocks']:
        for line in block.get('lines',[]):
            y=line['bbox'][1]
            if .09*height < y < .9*height:continue
            raw=''.join(s['text'] for s in line['spans']).strip()
            if re.fullmatch(r'(?i)(?:page\s*)?(?:\d{1,9}[-–])?\d{1,6}(?:\s*(?:of|/)\s*\d{1,6})?',raw):
                labels.append({'text':raw,'y':round(y,1)})
    return labels


@lru_cache(maxsize=10)
def captions(path):
    import fitz
    out={}
    with fitz.open(path) as doc:
        for p in doc:
            text=unicodedata.normalize('NFKC',p.get_text())
            for match in CAP.finditer(text):
                part=' '.join(text[match.start():match.start()+370].split())[:170]
                out.setdefault(key(match),[]).append(dict(page=p.number+1,caption=part,margin_candidates=margins(p)))
    return out


def check(case_dir,result):
    notes=[]
    def walk(obj):
        if isinstance(obj,list):
            for value in obj:walk(value)
        if not isinstance(obj,dict):return
        for v in obj.values():walk(v)
        path=obj.get('source') or obj.get('file') or obj.get('pdf')
        loc=obj.get('location')
        if not isinstance(path,str) or not isinstance(loc,str) or not path.lower().endswith('.pdf'):return
        file=case_dir/Path(path).name
        if not file.is_file() or file.is_symlink():return
        try:info=captions(file)
        except (ImportError,OSError,ValueError,RuntimeError):return
        for section in re.split('[;；]',loc):
            pages=PAGE.findall(section)
            if len(pages)!=1:continue
            a,b=pages[0];lower,upper=int(a),int(b or a)
            for label in LABEL.finditer(section):
                k=key(label)
                found=sorted({v['page'] for v in info.get(k,[])})
                if found and not any(lower<=n<=upper for n in found):
                    notes.append(dict(source=file.name,location=section,element=k,caption_pages=found))
    walk(result)
    return notes


"""Retrieve repeated row labels across tables, with nearby discussion and values keyed by original column."""
def across(path,tables=None):
    from table_view import scan
    import fitz
    groups={}
    for index,t in enumerate(scan(path) if tables is None else tables):
        for row in t['rows']:
            key=re.sub(r'\s+', ' ',row['name']).strip().casefold()
            if key:groups.setdefault(key,[]).append(dict(grid=index+1,page=t['page'],row=row['name'],columns=row['values']))
    repeated=[items for items in groups.values() if len({x['grid'] for x in items})>1]
    if not repeated:return []
    pages={x['page'] for items in repeated for x in items}
    references=[]
    for tag,results in captions(path).items():
        if tag.startswith('Table ') and any(x['page'] in pages for x in results):references.append(tag)
    context=[]
    with fitz.open(path) as doc:
        order=sorted(range(1,len(doc)+1),key=lambda i:min(abs(i-p) for p in pages))
        for page in order:
            raw=unicodedata.normalize('NFKC',doc[page-1].get_text())
            text=' '.join(raw.split())
            for m in LABEL.finditer(text):
                if key_for_label(m) not in references:continue
                if any(n['page']==page and abs(m.start()-n['offset'])<240 for n in context):continue
                prior=text[max(0,m.start()-510):m.end()+150]
                if re.search(r'(?:\d+\.\d+[ %]*){5}',prior) and CAP.match(text[m.start():]):continue
                context.append(dict(page=page,offset=m.start(),excerpt=prior))
    return {'same_row_candidates':repeated[:15],'discussion':context[:9],
            'review':'逐行配对。先从题注和讨论核对相同划分、指标和数据集，再选各自的列。grid 是识别顺序，不是表号。同名行只是线索。'}

key_for_label=key

if __name__=='__main__':
    for f in sys.argv[1:]:
        p=Path(f)
        repeated=across(p)
        if repeated:print(json.dumps({f:repeated},ensure_ascii=False))
        print(json.dumps({f:captions(p)},ensure_ascii=False))
