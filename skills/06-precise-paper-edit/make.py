"""Assemble selectable evidence-bound revisions. No automatic attribution of causality."""
from material import *
from narrate import expand

def produce(data,ts,out):
    import tool
    from paired_text import series
    pairs=expand(ts,data)
    pairs.update(series(data))
    original=[];draft=[]
    for change in data['edits']:
        k=change['id']
        text=change['original']
        original.append(dict(id=k,text=text))
        parts=[];evidence=[]
        for piece in change['parts']:
            if isinstance(piece,str):parts.append(piece)
            else:
                q=pairs[piece['pair']]
                parts.append(q['text']);evidence.append(q)
        draft.append(dict(id=k,text=''.join(parts),reason=change['reason'],type=change.get('type','实验比较'),
                          support=evidence+change.get('support',[])))
    batch=dict(source=original,draft=draft,accept=data.get('accept',[x['id'] for x in original]))
    if 'current' in data:batch['current']=data['current']
    result=tool.run(batch)
    actual={r['id']:r['text'] for r in result['selected']}
    applied=[r['id'] for r in result['aligned'] if r['id'] in batch['accept'] and r['source']!=r['draft'] and actual.get(r['id'])==r['draft'] and not any(h[0]==r['id'] and 'manual edit' in h[1] for h in result['review'])]
    save(out/'changes.json',dict(changes=result['aligned'],accepted=applied,pairs=pairs,review=result['review']))
    clean=result['clean']
    if isinstance(clean,list):clean=data.get('separator','\n\n').join(r['text'] if isinstance(r,dict) else r for r in clean)
    (out/'clean.md').write_text(clean+'\n',encoding='utf8')
    print(clean)


if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('python3 make.py recipe.json OUTPUT_DIRECTORY')
    p=Path(sys.argv[1])
    data=load(p)
    out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    data.setdefault('tables',[])
    from table_view import fill_group
    for group in data.get('series',[]):
        if 'column_file' in group:fill_group(group,p.parent)
    produce(data,tables(data,p.parent),out)
