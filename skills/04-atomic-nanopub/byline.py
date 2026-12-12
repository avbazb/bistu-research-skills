"""Check a source author list against the supplied PDF front page."""
import argparse,json,re,unicodedata
from pathlib import Path
import fitz


def check(path,authors):
    with fitz.open(path) as doc:
        meta=doc.metadata.get('author','') or ''
        raw=unicodedata.normalize('NFKC',doc[0].get_text())
    top=re.split(r'(?im)^(?:abstract|summary|摘要)\b',raw)[0][:2600]
    lines=[s.strip() for s in top.splitlines() if s.strip()]
    def fold(name):
        return ''.join(c for c in unicodedata.normalize('NFKC',name).casefold() if c.isalpha())
    submitted=[fold(x) for x in authors]
    candidates=[]
    for i,s in enumerate(lines):
        if i and re.fullmatch(r'\S+@\S+',s) and '@' not in lines[i-1] and 2<=len(lines[i-1].split())<=6:
            candidates.append(lines[i-1])
    listed=[n.strip() for n in meta.split(';') if n.strip()]
    if len(listed)>1 and all(fold(n) in fold(top) for n in listed):candidates=listed
    gaps=[x for x in candidates if fold(x) not in submitted]
    missing=[x for x in authors if fold(x) not in fold(top)]
    return dict(file=path.name,byline_candidates=candidates,check_omissions=gaps,not_found_on_first_page=missing,
                check_order=bool(candidates) and [fold(x) for x in candidates]!=submitted,
                verify_manually=not candidates or bool(gaps or missing))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pdf',type=Path)
    p.add_argument('claims',type=Path)
    p.add_argument('source_id')
    a=p.parse_args()
    row=next((s for s in json.loads(a.claims.read_bytes())['sources'] if s['id']==a.source_id),None)
    if not row or not isinstance(row.get('authors'),list):p.error('provide source ID and authors array')
    print(json.dumps(check(a.pdf,row['authors']),ensure_ascii=False))
