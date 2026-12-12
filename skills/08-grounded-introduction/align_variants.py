"""Group parallel comparisons in the same region of a PDF table. Inspect original captions for conditions."""
import re
from collections import defaultdict
from pair_rows import NUM
def trailing(words):
    """Find right-aligned number columns, allowing size/parameter fields earlier on the row."""
    groups=[]
    for w in sorted(words,key=lambda w:w[1]+w[3]):
        cy=(w[1]+w[3])/2
        if not groups or abs(groups[-1][0]-cy)>2.4:groups.append((cy,[]))
        groups[-1][1].append(w)
    for cy,items in groups:
        items.sort(key=lambda w:w[0])
        j=len(items)
        while j and NUM.fullmatch(items[j-1][4]):j-=1
        if j==0 or not 2<=len(items)-j<=10:continue
        prefix=' '.join(w[4] for w in items[:j])
        field=re.search(r' (?:\d+(?:\.\d+)?\s*(?:[KMG]|[kmg]?[Bb]|[Mm]illion))$',prefix)
        extra=field.group(0).strip() if field else ''
        if field:prefix=prefix[:field.start()]
        clean=re.sub(r'\s*\[\d+(?:,\s?\d+)*\]', '',prefix).strip()
        clean=re.sub(r'\s*\([^()]*\)$','',clean).strip()
        name,_,change=clean.partition(' + ')
        if not name or name.startswith('+') or len(prefix)>82:continue
        yield dict(name=name,change=change,qualifier=extra,row=prefix,values=[w[4] for w in items[j:]],
                   x=[round(w[2],1) for w in items[j:]],y=round(cy,1))

def families(rows):
    pending={}
    matches=defaultdict(list)
    block=0
    for line in rows:
        key=(line['name'],line['qualifier'])
        if not line['change']:
            if key in pending or (pending and line['y']-max(t['y'] for t in pending.values())>95):
                pending.clear()
                block+=1
            pending[key]=line
            continue
        first=pending.get(key)
        if not first or line['y']-first['y']>75:continue
        if len(first['x'])!=len(line['x']) or any(abs(a-b)>6 for a,b in zip(first['x'],line['x'])):continue
        group=matches[block,line['change']]
        if group and line['y']-group[-1]['y']>85:continue
        group.append(dict(name=line['name'],before_y=first['y'],right=line['x'][-1],before=first['row'],after=line['row'],size=line['qualifier'],y=line['y'],
                          before_values=first['values'],after_values=line['values']))
    return [dict(change=name,pairs=series) for (_,name),series in matches.items() if len({s['before'] for s in series})>1]

def scan_pairs(path):
    import fitz
    seen=set()
    result=[]
    with fitz.open(path) as doc:
        for pg in doc:
            w=pg.rect.width
            words=pg.get_text('words')
            for lo,hi in [(0,w),(0,w/2),(w/2,w)]:
                local=[s for s in words if s[0]>=lo and s[2]<=hi]
                for series in families(trailing(local)):
                    key=(pg.number,tuple((s['before'],s['y']) for s in series['pairs']))
                    if key in seen:continue
                    seen.add(key)
                    # Choose a physically adjacent caption in the same column, never just a document-wide mention.
                    rows=series['pairs']
                    top=min(r['before_y'] for r in rows);bottom=max(r['y'] for r in rows)
                    right=rows[0]['right'];captions=[]
                    for x0,y0,x1,y1,text,*_ in pg.get_text('blocks'):
                        if x0>right or x1<right-42:continue
                        import unicodedata
                        caption=' '.join(unicodedata.normalize('NFKC',text).split())
                        tag=re.match(r'^(Table\s+(?:\d+|[IVX]+)|表\s*\d+)\s*[:.：]',caption)
                        if not tag:continue
                        distance=min(abs(y0-bottom),abs(y1-top))
                        if distance>64:continue
                        same=sum(r['name'].casefold() in caption.casefold() for r in rows)
                        captions.append((distance-20*same,tag[1],caption[:320],[round(v,1) for v in (x0,y0,x1,y1)]))
                    if captions:
                        _,name,cap,box=min(captions)
                        series=dict(printed_label=name,caption=cap,caption_box=box,**series)
                    result.append(dict(page=pg.number+1,region=[lo,hi],**series))
    return result[:10]

def panel_claim(item,sources,base):
    from decimal import Decimal
    from pathlib import Path
    spec=item['panel'];sid=spec['source']
    path=Path(sources[sid]['file'])
    if not path.is_absolute():path=next((p for p in (base/path,Path('/input')/path) if p.is_file()),base/path)
    results=[r for r in scan_pairs(path) if r['page']==spec['page'] and r.get('printed_label')==spec['table']
             and r['change']==spec['change']]
    if len(results)!=1:raise ValueError('select one panel using the page, printed_label and change from locate.py')
    panel=results[0]
    scope=spec['scope']
    if not scope or scope not in panel['caption']:raise ValueError('choose the exact scope printed in '+panel['caption'])
    unit=spec['unit'];du='个百分点' if unit=='%' else unit
    k=spec['column']-1
    if k<0:raise ValueError('count the outcome columns starting at 1')
    refs=[];clauses=[];outcomes=[]
    for pair in panel['pairs']:
        a=pair['before_values'][k];b=pair['after_values'][k]
        delta=Decimal(b.rstrip('%'))-Decimal(a.rstrip('%'))
        change=('上升' if delta>0 else '下降')+str(abs(delta))+du if delta else '持平'
        outcomes.append([pair['name']+' 的'+spec['metric'],unit,a,b])
        clauses.append(pair['name']+' 的'+spec['metric']+'从'+a.rstrip('%')+unit+'变为'+b.rstrip('%')+unit+'，'+change)
        for row,v,y in [(pair['before'],a,pair['before_y']),(pair['after'],b,pair['y'])]:
            refs.append(dict(id=sid,location=f"{path.name} 物理页 {panel['page']} {panel['printed_label']} {row}",
                             row=row,quote=v,physical_page=panel['page'],y=y,caption=panel['caption']))
    if spec.get('arms'):
        from contrast import named_claim
        return named_claim(item,spec,outcomes,refs)
    return dict(item,text=spec['citation']+'在 '+scope+' 上'+spec['treatment'].strip('。 ，')+'，'+'。'.join(clauses)+'。',
                support=refs+item.get('support',[]))
