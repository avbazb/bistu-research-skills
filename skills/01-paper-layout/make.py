"""Reconstruct article text, figure legends and rectangular tables from one ordered page map."""
from material import *

def produce(data,ts,out):
    import fitz
    from body_flow import ordered,render
    from collections import Counter
    import unicodedata
    lexicons={};wraps=[]
    def flow(blocks):
        def word(m):
            a,b=m.groups()
            join=a+b
            keep=a+'-'+b
            key=keep.casefold()
            merged=part.get('joins',{}).get(key)
            if merged is None:
                together,separate=lex[join.casefold()],lex[key]
                # Resolve from the paper first, then distinguish productive prefixes
                # and standalone words from a word split at the printed margin.
                retain=a.casefold() in ('pre','post','co','re','non','cross','multi','self','well','semi','anti','ex','full','low','high','real','state','end','bag','long','short','fine','large') or (b.casefold() not in ('ive','able','ious','ly','ible','ing','itive','tion','ation','ments','ment','tions','ent','ence','ed') and lex[a.casefold()]>1 and lex[b.casefold()]>1)
                merged=join if (together>separate or (not together and not separate and not retain)) else keep
            wraps.append(dict(page=n,file=f.name,printed=a+'- '+b,rendered=merged))
            return merged
        return re.sub(r'([a-zA-Z]+)- ([a-z]+)',word,render(blocks)).strip()
    segments=[];legends=[];chunks=[];tables=[];sets={}
    for part in data.get('pages',[]):
        f=Path(part['file'])
        if not f.is_absolute():f=p.parent/f
        n=part['page']
        with fitz.open(f) as pdf:
            pg=pdf[n-1]
            if f not in lexicons:
                lexicons[f]=Counter(k for sheet in pdf for k in re.findall('[a-z]+(?:-[a-z]+)*',unicodedata.normalize('NFKC',sheet.get_text()).casefold()))
            lex=lexicons[f]
            if part.get('frames'):
                blocks=ordered(pg,part['frames'])
                segments.append(dict(file=f.name,page=n,frames=blocks))
                chunks.append(flow(blocks))
            for t in ts.values():
                if t.get('caption_box') and t['file']==f.name and t.get('page')==n:
                    t['caption']=' '.join(flow(ordered(pg,[t['caption_box']])).split())
            for name,region in part.get('legends',{}).items():
                g=ordered(pg,[region])
                legends.append(dict(file=f.name,page=n,id=name,text=' '.join(flow(g).split()),bbox=region))
    for k,t in ts.items():
        name=t.get('csv',k+'.csv')
        if Path(name).name!=name or not name.endswith('.csv'):raise ValueError('choose a CSV filename')
        title=t.get('table',k)
        first=t.get('label','item')
        headers=[first,*t['columns']]
        if name not in sets:sets[name]=[headers]
        elif sets[name][0]!=headers:raise ValueError('continuation needs matching headers')
        cells=[]
        for r in t['rows']:
            line=[r['name'],*r['values'].values()]
            merged=len(sets[name])
            sets[name].append(line)
            for j,(col,val) in enumerate(zip(headers,line),1):
                cells.append(dict(row=r['index'],column=j,csv_line=merged+1,header=col,text=val,
                     page=r.get('page'),bbox=r.get('box') if j==1 else r.get('boxes',{}).get(col),source_line=r.get('line')))
        tables.append(dict(id=k,table_number=title,caption_bbox=t.get('caption_box'),caption=t.get('caption',''),file=t['file'],page=t.get('page'),
             csv=name,header=headers,header_cells=[dict(column=j+1,text=text,bbox=b,page=t.get('page')) for j,(text,b) in enumerate(zip(headers,t.get('header_boxes',[]))) if b],cells=cells,scope=t.get('scope','')))
    for name,rows in sets.items():
        with (out/name).open('w',encoding='utf8',newline='') as f:csv.writer(f).writerows(rows)
    save(out/'structure.json',dict(coordinates='unrotated page points, origin upper left',tables=tables,figures=legends,body=segments,line_wraps=wraps))
    if chunks:(out/'body.txt').write_text('\n\n'.join(chunks)+'\n',encoding='utf8')
    print('table regions',len(ts),'CSV files',len(sets),'cells',sum(len(t['cells']) for t in tables),'legends',len(legends))


if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('python3 make.py recipe.json OUTPUT_DIRECTORY')
    p=Path(sys.argv[1])
    data=load(p)
    out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    data.setdefault('tables',[])
    produce(data,tables(data,p.parent),out)
