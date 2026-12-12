"""Index paragraphs with their original identifiers or physical PDF blocks."""
import hashlib
import json
import re
from pathlib import Path

def compact(s):
    return ' '.join(str(s).split())

def first(o, keys, default=None):
    return next((o[k] for k in keys if k in o and o[k] not in ('', None)), default)

def paragraphs(obj, sid=None, article=True):
    """Walk common JATS exports, retaining assigned IDs. Never deduce a page from an ID."""
    if isinstance(obj, list):
        for sub in obj:
            yield from paragraphs(sub, sid, False)
    elif isinstance(obj, dict):
        sid = first(obj, ['source_id', 'paper_id', 'article_id', 'doc_id'], sid)
        pid = first(obj, ['paragraph_id', 'para_id', 'pid', 'p_id', 'id'])
        text = first(obj, ['text', 'paragraph_text', 'content', 'paragraph', 'plain_text', 'raw_text'])
        if not article and pid is not None and isinstance(text, str):
            yield sid, str(pid), text
            return
        for key, item in obj.items():
            if key in ('authors', 'references', 'bibliography', 'metadata', 'footnotes'):
                continue
            if key in ('paragraphs', 'paras') and isinstance(item, dict):
                for k, value in item.items():
                    if isinstance(value, str):
                        yield sid, str(k), value
                    elif isinstance(value, dict):
                        yield from paragraphs(dict({'paragraph_id': k}, **value), sid, False)
            elif isinstance(item, (dict, list)):
                yield from paragraphs(item, sid, False)

def load(path, sid=None, pages=()):
    path = Path(path)
    raw = path.read_bytes()
    meta = dict(file=path.name, sha256=hashlib.sha256(raw).hexdigest())
    texts, boxes = {}, {}
    if path.suffix.lower()=='.pdf':
        import fitz
        with fitz.open(path) as doc:
            for page in pages or range(1, len(doc)+1):
                for block in doc[page-1].get_text('blocks'):
                    if block[6]!=0 or not block[4].strip():
                        continue
                    pid = f'p{page}b{block[5]}'
                    texts[pid] = block[4]
                    boxes[pid] = dict(pdf_pages=[page], bbox=[round(x,2) for x in block[:4]])
    else:
        data = json.loads(raw)
        records = list(paragraphs(data))
        ids = {str(s) for s, _, _ in records if s is not None}
        if sid is None and len(ids)==1:
            sid = next(iter(ids))
        if sid is None and ids:
            raise ValueError(f'{path.name}: select source_id from {sorted(ids)}')
        for s, pid, text in records:
            if s is not None and str(s)!=sid:
                continue
            if pid in texts and compact(texts[pid])!=compact(text):
                raise ValueError(f'{sid}/{pid} refers to two paragraphs. Supply one article file at a time.')
            if compact(text):
                texts[pid] = text
        if isinstance(data, dict) and len(ids)<=1:
            for k in ('doi','title','authors','license'):
                if k in data:
                    meta[k] = data[k]
    if not texts:
        raise ValueError(f'{path.name}: no text for {sid}. Inspect source_id, paragraph_id and the text field. '
                         'Use a per-paper JSON with paragraphs keyed by original ID, or read scanned pages manually.')
    return dict(meta, id=sid or path.stem, paragraphs=texts), boxes

def resolve_id(source,pid):
    if pid in source['paragraphs']:return pid
    if re.fullmatch(r'L[1-9][0-9]*',pid) and int(pid[1:])<=len(source['paragraphs']):
        return list(source['paragraphs'])[int(pid[1:])-1]
    return pid

def excerpt(source, boxes, at, numbers=()):
    """Copy a contiguous source interval including every selected operand."""
    pid, _, needle = str(at).partition('#')
    pid=resolve_id(source,pid)
    if pid not in source['paragraphs']:
        raise ValueError(f"{source['id']}/{pid}: unknown paragraph. Use --show.")
    text = compact(source['paragraphs'][pid])
    def span(key, numeric=False):
        token = re.escape(compact(key))
        if numeric:
            token = r'(?<![\d.])'+token+r'(?!\d|\.\d)'
        hits = list(re.finditer(token, text, re.I))
        if not hits:
            raise ValueError(f"{source['id']}/{pid} lacks {key!r}. See --show.")
        return hits
    if needle:
        markers = span(needle)
        if len(markers)>1 and numbers:
            raise ValueError(f'{pid}: extend the row label after # to make it unique')
        start, end = markers[0].span()
    elif numbers:
        start, end = span(numbers[0],True)[0].span()
    else:
        start, end = 0, len(text)
    for number in numbers:
        hits = span(number, True)
        best = min(hits, key=lambda m: (m.start()<start, abs(m.start()-start)))
        if needle and best.start()<start and best.end()<=start:
            raise ValueError(f'{pid}: start the selection at or before the value {number}')
        start, end = min(start,best.start()), max(end,best.end())
    if needle or numbers:
        breaks = list(re.finditer(r'[。！？]|[.!?](?=\s|$)',text))
        before = max([b.end() for b in breaks if b.end()<=start] or [0])
        after = min([b.end() for b in breaks if b.start()>=end] or [len(text)])
        start, end = max(before,start-80), min(after,end+100)
    quote = text[start:end].strip()
    entry = dict(source_id=source['id'], paragraph_id=pid, quote=quote,
                 location=f"{source['file']} · {pid}", **boxes.get(pid,{}))
    if pid in boxes:
        entry['location']+=f" (physical PDF page {entry['pdf_pages'][0]})"
    return entry


def row_for_pair(source,boxes,first,second):
    # Recover a unique nearby block only.
    pid=first[0]
    if not boxes or pid!=second[0] or pid not in boxes:return None
    page=boxes[pid]['pdf_pages']
    x,y,r,b=boxes[pid]['bbox']
    def occurs(s,value):
        return re.search(r'(?<![\d.])'+re.escape(str(value))+r'(?!\d|\.\d)',s)
    def matches(key):
        text=compact(source['paragraphs'][key])
        return all(occurs(text,row[2]) for row in (first,second))
    if matches(pid):return None
    if not re.search(r'(?i)\b(?:tab(?:le)?\.?|figure|fig\.)\s*(?:\d+|[ivxlcdm]+)\b|表\s*\d+',source['paragraphs'][pid]):
        return None
    selected=[]
    for key,where in boxes.items():
        if where['pdf_pages']!=page or not matches(key):continue
        a,c,d,e=where['bbox']
        if min(d,r)>max(x,a) and max(c-b,y-e)<95:
            selected.append(key)
    return selected[0] if len(selected)==1 else None
