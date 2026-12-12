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


if __name__=='__main__':
    for f in sys.argv[1:]:
        from cite_check import header
        print(json.dumps({f:{"title_page_check_first":header(f)}},ensure_ascii=False))
        from summary_rows import inspect_tables
        checks=list(inspect_tables(Path(f)))
        if checks:print(json.dumps({f:checks},ensure_ascii=False))
        print(json.dumps({f:captions(Path(f))},ensure_ascii=False,indent=2))
