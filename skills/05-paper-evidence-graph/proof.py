"""Bind short excerpts to actual input and final output. Run from the same working directory each time."""
import argparse
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import unicodedata


def norm(text):
    # Preserve case, signs, superscripts and decimal punctuation.
    text = text.translate(str.maketrans({'ﬁ':'fi','ﬂ':'fl','ﬀ':'ff','ﬃ':'ffi','ﬄ':'ff','\xad':''}))
    return ' '.join(unicodedata.normalize('NFC',text).split())


@lru_cache(maxsize=96)
def load(name, page):
    path = Path(name)
    if path.suffix.lower() == '.pdf':
        if type(page) is not int or page < 1:
            raise ValueError('PDF needs a physical page starting from 1')
        try:
            import fitz
        except ImportError:
            content = subprocess.check_output(['pdftotext','-layout','-f',str(page),'-l',str(page),str(path),'-'],timeout=20)
            return [(i,x,None) for i,x in enumerate(content.decode().splitlines(),1)]
        with fitz.open(path) as pdf:
            if pdf.needs_pass or page > len(pdf):
                raise ValueError('page unavailable or encrypted')
            blocks = pdf[page-1].get_text('dict',flags=0)['blocks']
            lines = [line for block in blocks for line in block.get('lines',[])]
            return [(i,''.join(s['text'] for s in line['spans']),[round(x,2) for x in line['bbox']])
                    for i,line in enumerate(lines,1)]
    if page is not None:
        raise ValueError('use lines, not page, for text inputs')
    return [(i,x,None) for i,x in enumerate(path.read_text(encoding='utf-8-sig').splitlines(),1)]


@lru_cache(maxsize=96)
def sha(name):
    return hashlib.sha256(Path(name).read_bytes()).hexdigest()


def locate(anchor):
    name = anchor['file']
    page = anchor.get('page')
    lines = load(name, page)
    if 'lines' in anchor:
        i,j = anchor['lines']
        if not 1 <= i <= j <= len(lines):
            raise ValueError('line range outside input')
        lines = lines[i-1:j]
    quote = norm(anchor['quote'])
    if not quote:
        raise ValueError('empty quote')
    words = [(num,word,box) for num,line,box in lines for word in norm(line).split()]
    hay = ' '.join(x[1] for x in words)
    pattern = (r'(?<![\d.−+-])' if quote[0].isdigit() else '')+re.escape(quote)+(r'(?!\d|\.\d)' if quote[-1].isdigit() else '')
    hits = list(re.finditer(pattern,hay))
    if len(hits)!=1:
        raise ValueError(f'{len(hits)} matches in {name} for {quote[:65]!r}. Check print order or specify lines.')
    a,b=hits[0].span()
    offsets={}
    pos=0
    for n,word,box in words:
        if pos<b and pos+len(word)>a:
            offsets[n]=box
        pos+=len(word)+1
    result=dict(file=name,sha256=sha(name),lines=[min(offsets),max(offsets)],quote=anchor['quote'])
    if page:
        result.update(page=page,boxes=[b for b in offsets.values() if b])
    return result


def verify(rows):
    checked=[]; issues=[]; seen=set()
    if not isinstance(rows,list) or not rows:
        raise ValueError('provide a nonempty link array')
    for i,row in enumerate(rows,1):
        try:
            key=row['id']
            if not key or key in seen: raise ValueError('empty or duplicate ID')
            seen.add(key)
            if not isinstance(row['sources'],list) or not row['sources']: raise ValueError('missing sources')
            checked.append(dict(id=key,target=locate(row['target']),sources=[locate(s) for s in row['sources']],
                                note=row.get('note','')))
        except (KeyError, IndexError, ValueError, TypeError, OSError, subprocess.SubprocessError) as e:
            issues.append(dict(row=i,reason=str(e)))
    return dict(requested=len(rows),matched=len(checked),links=checked,issues=issues)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('--page',type=int)
    p.add_argument('--find',help='Print numbered lines matching a regular expression. Use --page for PDF.')
    p.add_argument('--out',type=Path)
    a=p.parse_args()
    if a.find:
        for n,s,_ in load(str(a.input),a.page):
            if re.search(a.find,norm(s),re.I): print(n,s)
        return
    rows=json.loads(a.input.read_bytes())
    result=verify(rows)
    if a.out:
        if a.out.resolve() in {a.input.resolve()} | {Path(s['file']).resolve() for r in rows if isinstance(r,dict) for s in [r.get('target'),*(r.get('sources') or [])] if isinstance(s,dict) and s.get('file')}:
            p.error('choose an unused audit path')
        a.out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
        result.pop('links')
    print(json.dumps(result,ensure_ascii=False))
    return int(bool(result['issues']))


if __name__=='__main__':
    sys.exit(main())
