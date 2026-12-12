"""Compare candidate publication identifiers with the actual first page."""
from pathlib import Path
import re
import unicodedata


def metadata(text):
    normalized=unicodedata.normalize("NFKC",text)
    front=normalized[:750]+"\n"+normalized[-420:]
    lines=[s.strip() for s in front.splitlines() if re.search(r'(?i)\barxiv\b|doi[: ]|proceedings|copyright|published|journal|\b(?:19|20)\d{2}\b',s)]
    return list(dict.fromkeys(lines))[:6]


def identifiers(text):
    return {x.lower() for x in re.findall(r'(?i)arxiv(?:\s*:\s*|\.org/(?:abs|pdf)/)(\d{4}\.\d{4,5}(?:v\d+)?)',text)}


def review(text,fronts):
    notes=[]
    available={code for page in fronts.values() for code in identifiers(page)}
    families={code.partition('v')[0] for code in available}
    for code in sorted(identifiers(text)):
        # An unversioned citation names the paper. A revision claim must match exactly.
        if code not in available and code not in families:
            notes.append(dict(identifier=code,review="未在所给 PDF 首页找到这一预印本标识。若指所给文件，请按实物版本核对年份、会议或期刊。",metadata={name:metadata(s) for name,s in fronts.items()}))
    return notes


def first_pages(folder):
    import fitz
    result={}
    for f in sorted(Path(folder).glob('*.pdf')):
        if f.is_symlink():continue
        try:
            with fitz.open(f) as doc:
                if len(doc) and not doc.needs_pass:result[f.name]=doc[0].get_text()
        except (OSError,RuntimeError,ValueError):continue
    return result


if __name__=='__main__':
    import json,sys
    pages=first_pages(sys.argv[1])
    summary={k:metadata(v) for k,v in pages.items()}
    for file in sys.argv[2:]:
        summary[file]=review(Path(file).read_text(encoding="utf8"),pages)
    print(json.dumps(summary,ensure_ascii=False,indent=2))
