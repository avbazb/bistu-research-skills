"""Check PDF-point cell coordinates against original words, without modifying either file."""
import argparse
import json
import math
import re
import unicodedata
from pathlib import Path


def cells(obj, page=None):
    if isinstance(obj, list):
        for x in obj:
            yield from cells(x, page)
    elif isinstance(obj, dict):
        page=next((obj[k] for k in ('physical_page','page_physical','pdf_page','page') if k in obj),page)
        bounds=next((obj[k] for k in ('bbox','box','box_pt','bbox_pt') if k in obj),None)
        if isinstance(bounds,list) and len(bounds)==4 and 'text' in obj and str(page).isdigit():
            yield int(page),str(obj['text']).strip(),bounds,obj.get('row'),obj.get('column')
        else:
            for child in obj.values():
                if isinstance(child,(dict,list)):
                    yield from cells(child,page)


def audit(doc, obj):
    notes=[]
    checked=matched=0
    pages={}
    counts={}
    norm=lambda x:unicodedata.normalize('NFKC',x).replace('−','-').strip()
    for p,text,box,r,c in cells(obj):
        if not 1<=p<=len(doc):
            why='invalid_physical_page'
        elif not all(isinstance(v,(int,float)) and math.isfinite(v) for v in box):
            why='invalid_box'
        else:
            if p not in pages:
                pg=doc[p-1]
                by_word={}
                for x,y,u,v,w,*_ in pg.get_text('words'):
                    by_word.setdefault(norm(w),[]).append(((x+u)/2,(y+v)/2))
                pages[p]=(pg.cropbox.width,pg.cropbox.height,by_word)
            width,height,words=pages[p]
            x,y,u,v=box
            if not (-1<=x<u<=width+1 and -1<=y<v<=height+1):
                why='outside_page_or_reversed'
            elif words and re.fullmatch(r'(?=.*\d)[\w.+,%\-−/]+',text):
                checked+=1
                if any(x<=a<=u and y<=b<=v for a,b in words.get(norm(text),[])):
                    matched+=1
                    continue
                why='check_token_at_position'
            else:
                continue
        counts[why]=counts.get(why,0)+1
        if len(notes)<6:
            notes.append(dict(reason=why,page=p,row=r,column=c,text=text[:50],box=box))
    return dict(pages_pt={str(k):list(v[:2]) for k,v in pages.items()},
                tested_tokens=checked,matched_tokens=matched,flags=counts,examples=notes)


def inspect(pdf, structure):
    import fitz
    with fitz.open(pdf) as doc:
        if doc.needs_pass:return {'skip':'encrypted'}
        return audit(doc,json.loads(structure.read_bytes()))


def listed(folder,output,files):
    inputs={p.name:p for p in folder.glob('*.pdf') if p.is_file() and not p.is_symlink()}
    notes={}
    for name in sorted(files):
        path=(output/name).resolve()
        if not path.is_relative_to(output) or path.suffix.lower()!='.json' or not path.is_file():continue
        try:
            obj=json.loads(path.read_bytes())
            if not isinstance(obj,dict):continue
            source=Path(str(obj.get('source_pdf') or obj.get('source') or '')).name
            pdf=inputs.get(source) if source else next(iter(inputs.values())) if len(inputs)==1 else None
            if pdf is None or not next(cells(obj),None):continue
            data=inspect(pdf,path)
            if data.get('flags'):
                notes[name]=dict(data,action='用 cells.py --words 查原词框。按 PDF 点记录坐标，逐个核对原页和数据。不按截图像素估算。')
        except (ImportError,ValueError,RuntimeError,OSError) as e:
            notes[name]={'skip':str(e)[:180]}
    return notes


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('pdf',type=Path)
    ap.add_argument('structure',type=Path)
    args=ap.parse_args()
    print(json.dumps(inspect(args.pdf,args.structure),ensure_ascii=False,indent=2))