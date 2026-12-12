"""Locate body text in the supplied PDF and flag reversed columns and omitted headings."""
from pathlib import Path
import unicodedata,re,json,argparse
import fitz

def flat(s):
    return re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',s).casefold())

def inspect_page(page,body):
    w=page.cropbox.width
    text=flat(body)
    entries=[]
    absent=[]
    for block in page.get_text('blocks'):
        x,y,x1,y1,s=block[:5]
        if block[6]!=0 or y<0.035*page.cropbox.height:continue
        side='left' if x1<=w*.525 and x<w*.43 else 'right' if x>=w*.475 and x1>w*.55 else 'wide'
        if side=='wide':continue
        label=' '.join(s.split())
        headline=bool(re.match(r'^(?:[A-Z]|[IVXLCDM]+|\d+(?:\.\d+)*)\.\s+[A-Z]',label)) and len(label)<105
        key=flat(label)[:29]
        if len(key)<13:continue
        if key not in text:
            if headline:absent.append(label)
            continue
        if text.count(key)!=1 or (len(flat(s))<58 and not headline):continue
        entries.append(dict(side=side,y=round(y,1),start=label[:54],offset=text.index(key)))
    sequence=sorted(entries,key=lambda d:(d['side'],d['y']))
    l=[e for e in sequence if e['side']=='left']
    r=[e for e in sequence if e['side']=='right']
    warnings=[]
    if l and r and max(e['offset'] for e in l)>min(e['offset'] for e in r):
        warnings.append('右栏内容出现在部分左栏正文之前。若无通栏分隔，按左栏读完再读右栏。查前后页是否有跨页续句。')
    if absent:warnings.append('核对是否漏掉正文小标题。')
    return dict(page=page.number+1,read_again=warnings,missing_titles=absent,expected_if_two_columns=sequence)

def check_folder(inputs,outputs):
    pdfs=[p for p in inputs.glob('*.pdf') if not p.is_symlink()]
    body=outputs/'body.txt'
    if len(pdfs)!=1 or not body.is_file() or body.is_symlink():return []
    try:
        text=body.read_text(encoding='utf8')
        reports=[]
        with fitz.open(pdfs[0]) as doc:
            if doc.needs_pass:return []
            for pg in doc:
                rec=inspect_page(pg,text)
                if rec['read_again'] and len(rec['expected_if_two_columns'])>=2:reports.append(rec)
        return reports[:4]
    except (RuntimeError,ValueError,OSError):return []

if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('pdf',type=Path)
    ap.add_argument('page',type=int)
    ap.add_argument('body',type=Path)
    a=ap.parse_args()
    with fitz.open(a.pdf) as d:
        print(json.dumps(inspect_page(d[a.page-1],a.body.read_text(encoding='utf8')),ensure_ascii=False,indent=2))
