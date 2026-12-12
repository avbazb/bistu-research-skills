"""Locate old bibliography identifiers in the actual source PDFs, before renumbering."""
from pathlib import Path
import re
import sys
import json
import unicodedata

def dois(text):
    values={}
    for m in re.finditer(r'(?i)(?<!\d)10\.\d{4,9}/[-\w.()/:;]+',unicodedata.normalize('NFKC',text)):
        doi=m[0].rstrip('.,;:')
        if doi.endswith(')') and doi.count(')')>doi.count('('):doi=doi[:-1]
        values[doi.casefold()]=m.start()
    return values


def identities(text,fronts):
    text=unicodedata.normalize('NFKC',text)
    old={}
    for hit in re.finditer(r'\[(\d+)\]\s*([^\[\]\n；;。]{1,220})',text):
        for doi in dois(hit[2]):
            old.setdefault(hit[1],set()).add(doi)
    files={f:set(dois(data)) for f,data in fronts.items()}
    found=[]
    for num,keys in old.items():
        for doi in sorted(keys):
            matches=[f for f,ids in files.items() if doi in ids]
            found.append(dict(original_number=num,doi=doi,first_page_hits=matches))
    return found


def check(inputs,fronts):
    p=inputs/'task.md'
    if not p.is_file() or p.is_symlink():return []
    hits=identities(p.read_text(encoding='utf-8-sig'),fronts)
    # A bibliographic export supplied by the caller may contain identifiers absent from the PDF.
    for f in inputs.glob("*.json"):
        if not f.is_file() or f.is_symlink() or f.name=='case.json' or f.stat().st_size>2000000:continue
        try:records=json.loads(f.read_bytes())
        except (ValueError,OSError):continue
        if isinstance(records,dict):records=records.get("records",records.get("references",[records]))
        if not isinstance(records,list):continue
        for row in records:
            if not isinstance(row,dict):continue
            title=str(row.get('title',''))
            claim=dois(str(row.get('doi',row.get('DOI',''))))
            words=lambda s:re.findall(r'\w+',unicodedata.normalize('NFKC',s).casefold())
            if len(words(title))<4 or not claim:continue
            for name,page in fronts.items():
                other=set(dois(page))
                if other and not other.intersection(claim) and ' '.join(words(title)) in ' '.join(words(page[:1600])):
                    hits.append(dict(catalog=f.name,pdf=name,source_identifiers=sorted(other),catalog_identifiers=sorted(claim),
                                  review='题名相符但标识不同。核查版本、作者、页码，保留两个原始记录和取舍依据。'))
    return hits


def join_catalog(folder,fronts):
    """Return editable candidate entries only for matching title, author and year, or a matched DOI."""
    clean=lambda s:re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',str(s)).casefold())
    items=[]
    for path in sorted(folder.glob('*.json')):
        if path.name=='case.json' or path.stat().st_size>2000000:continue
        try:entries=json.loads(path.read_bytes())
        except (OSError,ValueError):continue
        if isinstance(entries,dict):entries=entries.get('records',entries.get('references',[entries]))
        if not isinstance(entries,list):continue
        for idx,row in enumerate(entries,1):
            if not isinstance(row,dict):continue
            doi=row.get('doi') or row.get('DOI','')
            required=set(dois(str(doi)))
            if not required:continue
            title=clean(row.get('title',''))
            byline=row.get('author','')
            year=str(row.get('year',''))
            found=[]
            for filename,page in fronts.items():
                front=clean(page[:1800])
                full=(len(title)>=12 and title in front and len(clean(byline))>=4 and clean(byline) in front and len(year)==4 and year in front)
                if full or required.intersection(dois(page)):found.append((filename,full))
            if len(found)!=1:continue
            name,strong=found[0]
            other=sorted(dois(fronts[name]))
            candidate=dict(row,id='ref'+str(len(items)+1),file=str((folder/name).resolve()),doi=str(doi))
            evidence=dict(catalog=path.name,record=idx,file=name,identifiers_in_pdf=[fronts[name][k:k+len(v)] if fronts[name][k:k+len(v)].lower()==v else re.search(re.escape(v),unicodedata.normalize("NFKC",fronts[name]),re.I)[0] for v,k in dois(fronts[name]).items()],catalog_doi=doi,
                matched_by='title, author, year' if strong else 'DOI on first page',
                use='核实版本后，正文书目选用可检索的出版目录 DOI。PDF 另印的标识保存在审校记录。' if strong and other and not required.intersection(other) else '用首页补足缺失题名和出版字段，核实作者与版本。')
            items.append(dict(entry=candidate,identity=evidence))
    return items


if __name__=='__main__':
    from source_version import first_pages
    inputs=Path(sys.argv[1])
    data=first_pages(inputs)
    items=join_catalog(inputs,data)
    if len(sys.argv)>2:
        Path(sys.argv[2]).write_text(json.dumps(dict(refs=[r['entry'] for r in items],identities=[r['identity'] for r in items]),ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(dict(publication_candidates=items,old=check(inputs,data),documents={name:dict(doi=sorted(dois(t)),heading=' '.join(t.split())[:225]) for name,t in data.items()}),ensure_ascii=False,indent=2))