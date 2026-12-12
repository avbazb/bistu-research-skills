"""Use one source identity for both the reference list and the paragraph evidence."""
import argparse
import json
from pathlib import Path
import re
from hashlib import sha256

def article(path):
    raw=path.read_bytes()
    d=json.loads(raw)
    items=d['paragraphs']
    if isinstance(items,dict):
        items=[dict(paragraph_id=k,text=v) if isinstance(v,str) else dict({'paragraph_id':k},**v) for k,v in items.items()]
    ids={str(item['source_id']) for item in items if item.get('source_id')}
    if len(ids)>1 or (ids and d.get('source_id') and str(d['source_id']) not in ids):
        raise ValueError(f'{path.name}: use the separate articles. A multi-paper index cannot share a single author list.')
    entries={}
    for item in items:
        key=str(item.get('paragraph_id',item.get('id','')))
        if not key or key in entries:raise ValueError(f'{path.name}: missing or repeated paragraph ID {key!r}')
        entries[key]=' '.join(item['text'].split())
    meta={k:d[k] for k in ('doi','year','title','authors','source_id') if k in d}
    return dict(meta,id=path.stem,file=path.name,sha256=sha256(raw).hexdigest()),entries

def connect(data,base):
    sources={s['id']:s for s in data.get('sources',[])}
    mapped={}
    def get(key):
        if key not in mapped:
            src=sources.get(key,{})
            file=Path(src.get('file',key+'.json'))
            path=next((x for x in [base/file,Path('/input')/file] if x.is_file()),None)
            if not path:raise FileNotFoundError(str(file))
            meta,rows=article(path)
            if src.get('doi') and meta.get('doi') and src['doi'].casefold()!=meta['doi'].casefold():
                raise ValueError(f'{key}: cited DOI and file DOI disagree. Use the correct source.')
            sources[key]=dict(dict(src,**meta),id=key)
            mapped[key]=rows
        return sources[key],mapped[key]
    def resolve(ref):
        if isinstance(ref,str):
            key,marker,position=ref.partition('@')
            if not marker:raise ValueError('use source@paragraph or an ordinary evidence object')
            pid,_,term=position.partition('#')
            ref=dict(id=key,paragraph_id=pid,find=term)
        if not ref.get('paragraph_id'):return ref
        key=ref['id']
        meta,rows=get(key)
        pid=str(ref['paragraph_id'])
        if pid not in rows:raise ValueError(f"{key}: no paragraph {pid} in {meta['file']}")
        text=rows[pid]
        term=ref.get('find') or ref.get('quote')
        if term:
            pos=text.casefold().find(term.casefold())
            if pos<0:raise ValueError(f"{key}@{pid}: select a continuous phrase from this article")
            text=text[max(0,pos-110):pos+len(term)+110]
        return dict(ref,id=key,paragraph_id=pid,quote=text,
                    location=f"{meta['file']} · {pid}",article={k:v for k,v in meta.items()
                    if k in ('year','authors','title','file','doi','source_id')})
    for item in data['claims']:
        for name in ('support','short_support'):
            if name in item:item[name]=[resolve(v) for v in item[name]]
        if 'support' in item.get('detail',{}):
            item['detail']['support']=[resolve(v) for v in item['detail']['support']]
    if mapped:data['sources']=list(sources.values())
    return data

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('files',type=Path,nargs='+')
    parser.add_argument('--find')
    args=parser.parse_args()
    for file in args.files:
        data=json.loads(file.read_bytes())
        if not isinstance(data,dict) or 'paragraphs' not in data:continue
        try:meta,rows=article(file)
        except ValueError as exc:
            print(exc);continue
        print(json.dumps(meta,ensure_ascii=False))
        for key,text in rows.items():
            if args.find and not re.search(args.find,text,re.I):continue
            print(file.stem+'@'+key,text)
