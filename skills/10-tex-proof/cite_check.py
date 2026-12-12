"""Preview the actual title page; detect a conflicting explicit title in a single source note."""
import re,unicodedata
from pathlib import Path

def header(path):
    import fitz
    with fitz.open(path) as doc:
        if doc.needs_pass or not len(doc):return ''
        blocks=sorted(doc[0].get_text('blocks'),key=lambda b:b[1])
        front=[]
        for block in blocks:
            if block[1]>.41*doc[0].rect.height:break
            s=unicodedata.normalize('NFKC',block[4]).strip()
            if re.match(r'^(abstract\b|摘要)',s,re.I):break
            if s:front.append(' '.join(s.split()))
        return '\n'.join(front)[:550]

def tokens(s):
    return re.findall(r'[^\W_]+',unicodedata.normalize('NFKC',s).casefold())

def mismatch(tex,front):
    # Only compare a quoted work title in a one-entry bibliography.
    if tex.count(r'\bibitem')!=1 or len(tokens(front))<5:return None
    item=tex.split(r'\bibitem',1)[1].split(r'\end{thebibliography}',1)[0]
    match=re.search(r"(?:\x60\x60|“|\x22)(.{8,220}?)(?:''|”|\x22)",item,re.S)
    if not match:return None
    title=match[1]
    words=set(tokens(title))
    if len(words)>=5 and len(words.intersection(tokens(front)))<len(words)*.55:
        return title
    return None

def single(entry,case_dir):
    paths=list(Path(case_dir).glob('*.pdf'))
    if len(paths)!=1:return None
    try:front=header(paths[0])
    except (RuntimeError,ValueError,OSError):return None
    title=mismatch(entry.read_text(encoding='utf8',errors='replace'),front)
    if title:return dict(quoted=title,first_page=front)
