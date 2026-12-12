"""Flag an apparent source-paper byline on a new summary. Never edit the author's manuscript."""
from pathlib import Path
import re,unicodedata

def normalize(s):
    return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())

def matches(source,front):
    body=source.partition(r'\begin{document}')[0]
    body=re.sub(r'(?m)(?<!\\)%[^\n]*','',body)
    byline=re.search(r'\\author\s*\{([^{}]*)\}',body)
    title=re.search(r'\\title\s*\{([^{}]+)\}',body)
    if not byline or not title:return []
    front=normalize(front)
    if normalize(title[1]) in front:return []
    names=re.split(r'\\and\b|\\\\|,|;|、',byline[1])
    return [s.strip() for s in names if len(s.strip())>=2 and '\\' not in s and normalize(s) in front]

def compare(entry,case_dir):
    import fitz
    source=entry.read_text(encoding='utf8',errors='replace')
    possible=[]
    for path in sorted(Path(case_dir).glob('*.pdf')):
        try:
            with fitz.open(path) as doc:
                if doc.needs_pass or not len(doc):continue
                found=matches(source,doc[0].get_text()[:1800])
                if found:possible.append(dict(source=path.name,byline=found))
        except (RuntimeError,ValueError,OSError):continue
    return possible
