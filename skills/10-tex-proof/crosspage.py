"""Match explicit caption-to-page references against the supplied PDFs."""
from pathlib import Path
import re
import json
from locate import captions, LABEL, key


def segments(text):
    # Keep each data record separate even when the file is minified.
    if text.lstrip().startswith(('{','[')):
        try:
            value=json.loads(text)
        except (ValueError,RecursionError):
            pass
        else:
            stack=[value]
            while stack:
                item=stack.pop()
                if isinstance(item,dict):
                    stack.extend(reversed([v for v in item.values() if isinstance(v,(dict,list))]))
                    yield ' '.join(str(v) for k,v in item.items() if isinstance(v,str) and k!='quote')
                elif isinstance(item,list):
                    stack.extend(reversed(item))
                elif isinstance(item,str):
                    yield item
            return
    yield text


def review(text, sources):
    return [item for block in segments(text) for item in review_block(block,sources)]


def review_block(text, sources):
    text=text.replace("~"," ").replace(r'\,',' ')
    patterns=r'(?:physical\s+(?:pdf\s+)?pages?|pdf\s+(?:physical\s+)?pages?|物理(?:页码|页|第))\s*(\d+)(?:\s*(?:--|–|至|-)\s*(\d+))?'
    mismatches=[]
    for part in re.split(r'(?<=[。！？])|(?<=\.)\s+(?=[A-Z])|\n\s*\n',text):
        for match in re.finditer(patterns,part,re.I):
            first=int(match[1])
            last=int(match[2] or first)
            labels=list(LABEL.finditer(part))
            if not labels:continue
            # Accept "Table 1; physical page 2" but prefer a label in the same clause.
            neighbors=[x for x in labels if not re.search(r'[;；\n]',part[min(x.start(),match.start()):max(x.start(),match.start())])]
            label=min(neighbors or labels,key=lambda x:abs(x.start()-match.start()))
            if abs(label.start()-match.start())>175:continue
            name=key(label)
            options={path:sorted({hit['page'] for hit in records[name]}) for path,records in sources.items() if name in records}
            if options and not any(first<=n<=last for candidates in options.values() for n in candidates):
                mismatches.append(dict(caption=name,written=match[0],source_pages=options,
                      action='Check this against the caption page, or identify the separate discussion page.'))
    return mismatches


def inventory(folder):
    sources={}
    for pdf in sorted(folder.glob('*.pdf')):
        if pdf.is_symlink() or not pdf.is_file():continue
        try:sources[pdf.name]=captions(pdf)
        except (OSError,ValueError,RuntimeError,ImportError):continue
    return sources


def check_documents(inputs,output):
    src=inventory(inputs)
    if not src:return []
    notes=[]
    for path in sorted(output.rglob('*')):
        if path.suffix.lower() not in ('.tex','.md','.txt','.json') or not path.is_file():continue
        if not path.resolve().is_relative_to(output.resolve()) or path.stat().st_size>1000000:continue
        for note in review(path.read_text(encoding='utf8',errors='replace'),src):
            item=dict(file=path.relative_to(output).as_posix(),**note)
            if item not in notes:notes.append(item)
    return notes[:12]
