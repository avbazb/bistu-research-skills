"""Compile human-readable source-addressed paragraphs into the standard manuscript object."""
from pathlib import Path
import re
import json

def material(path,pages=()):
    path=Path(path)
    if path.suffix.lower()=='.pdf':
        import fitz
        from locate import front
        from table_view import find_tables
        rows={}
        aligned={}
        with fitz.open(path) as doc:
            for pg in doc:
                if pages and pg.number+1 not in pages:continue
                for b in pg.get_text('blocks'):
                    if b[6]==0 and b[4].strip():
                        rows[f'p{pg.number+1}b{b[5]}']=' '.join(b[4].split())
                words=pg.get_text('words')
                for j,tab in enumerate(find_tables(words),1):
                    for n,r in enumerate(tab['rows'],1):
                        pid=f'p{pg.number+1}t{j}r{n}'
                        values={k:{'value':v,'bbox':b} for (k,v),b in zip(r['values'].items(),r['boxes'])}
                        boxes=[x['bbox'] for x in list(r['parameters'].values())+list(values.values())]
                        first=min(b[0] for b in boxes)
                        last=max(b[2] for b in boxes)
                        words_here=sorted((w[0],w[4]) for w in words if first<=(w[0]+w[2])/2<=last and abs((w[1]+w[3])/2-r['y'])<2.4)
                        if not words_here:continue
                        rows[pid]=' '.join(w for x,w in words_here)
                        aligned[pid]=dict(row=r['name'],settings=r['parameters'],metrics=values)
        return {'file':path.name,'first_page':front(path),'_aligned':aligned},rows
    from paragraphs import article
    meta,rows=article(path)
    return dict(meta,file=path.name),rows

def selected_rows(aligned,filters):
    """Look up the requested values in one parameter column, never across columns."""
    def parameter(row,key):
        if key=='row':return row['row']
        return row['settings'].get(key,{}).get('value')
    parsed=[]
    for query in filters:
        name,sep,items=query.partition('=')
        choices=[s.strip() for s in items.split(',') if s.strip()]
        if not sep or not choices:raise ValueError('use --select column=value1,value2')
        parsed.append((name.strip(),choices))
    if not parsed:return list(aligned.items())
    main,order=parsed[0]
    result=[]
    for wanted in order:
        match=[(pid,row) for pid,row in aligned.items() if parameter(row,main)==wanted and
               all(parameter(row,name) in values for name,values in parsed[1:])]
        if not match:print('Missing explicit row:',main,wanted,'Check the caption and blank cells on the original page.')
        if len(match)>1:print('Multiple settings for',main,wanted,'Compare all conditions below.')
        result.extend(match)
    return result

def listing(paths,find=None,pages=(),filters=()):
    for raw in paths:
        p=Path(raw)
        if p.suffix.lower()=='.json':
            obj=json.loads(p.read_bytes())
            if not isinstance(obj,dict) or 'paragraphs' not in obj:continue
        meta,rows=material(p,pages)
        aligned=meta.pop('_aligned',{})
        print(p.name,str(meta)[:448])
        from table_focus import focus
        for tip in focus(p,aligned):print(p.name,tip)
        if p.suffix.lower()=='.pdf' and not pages and not filters:
            from locate import across
            from intersect import candidates
            views=across(p)
            combined=candidates(p,views['same_row_candidates']) if views else []
            if combined:
                print('跨表同名行。先读两处表题和实验设置，判断能否比较同一个对象的变化。')
                for link in combined[:12]:print(p.name,json.dumps(link,ensure_ascii=False))
        for key,r in selected_rows(aligned,filters):
            settings=' '.join(k+'='+v['value'] for k,v in r['settings'].items())
            metrics=' '.join(k+'='+v['value'] for k,v in r['metrics'].items())
            if not filters and not settings and find and not re.search(find,r['row']+' '+metrics+' '+rows[key],re.I):continue
            print(f"{p.name}@{key}   {r['row']}   |   {metrics}")
        if filters and not find:continue
        for key,text in rows.items():
            if key in aligned:continue
            if not find or re.search(find,text,re.I):
                print(f'{p.name}@{key}',text)

def labelled_lines(text):
    """Recover label boundaries when several sourced sentences share a line."""
    ref=r'(?:[\w.-]+\.(?:pdf|json|txt|md)@[\w.-]+)'
    label=r'(?:@(?:plan|question|answer|unknown|test)|(?:@gap:)?'+ref+r'(?:\+'+ref+r')*)'
    return re.sub(r'(?<=[。！？!?；.])[ \t]*(?='+label+r'[ \t]+)', '\n',text).splitlines()

def manuscript(path,base):
    database={}
    aligned={}
    sources={}
    claims=[]
    section=False
    limits=None
    answer=None
    issues=[]
    def evidence(key):
        if key in ('question','plan'):
            caption='研究问题' if key=='question' else '拟议研究设计'
            sources[key]=dict(id=key,text=caption)
            return dict(id=key,location=caption,quote='研究者提出的问题' if key=='question' else '针对现有证据缺口提出的验证方案')
        name,sep,loc=key.partition('@')
        if not sep:raise ValueError(f'include the file and original block as filename@block: {key}')
        if name not in database:
            p=base/name
            if not p.is_file():p=path.parent/name
            meta,rows=material(p)
            database[name]=rows
            aligned[name]=meta.pop('_aligned',{})
            sources[name]=dict(meta,id=name)
        rows=database[name]
        if loc not in rows:raise ValueError(f'unknown original block: {key}')
        row=dict(id=name,location=f'{name} · {loc}',quote=rows[loc],paragraph_id=loc)
        if name.lower().endswith('.pdf'):
            row['page']=int(re.match(r'p(\d+)',loc)[1])
            row['location']=f"{name} · 物理页 {row['page']} · {loc}"
            if loc in aligned[name]:row.update(aligned[name][loc])
        else:
            row['article']={k:v for k,v in sources[name].items() if k in ('year','authors','title','file','doi','source_id')}
        return row
    for n,raw in enumerate(labelled_lines(path.read_text('utf-8-sig')),1):
        raw=raw.strip()
        if not raw:
            section=True
            continue
        if raw.startswith('#'):continue
        where,sep,text=raw.partition(' ')
        text=text.strip()
        if not sep or not text:raise ValueError(f'line {n} requires a label, a space, and the sentence')
        if where=='@range':
            limits=list(map(int,text.split()))
            continue
        if where=='@answer':
            answer=text
            continue
        if where=='@unknown':
            issues.append(text)
            continue
        kind='prior'
        row={'id':f's{n}','paragraph':section}
        if where in ('@plan','@question','@test'):
            kind='question' if where=='@question' else 'plan'
            refs=[evidence(kind)]
        else:
            if where.startswith('@gap:'):
                kind='gap'
                where=where[5:]
            refs=[evidence(k) for k in where.split('+')]
        if where=='@test':
            fixed,group,repeat,left,right,measures,criterion=[k.strip() for k in text.split('|')]
            metrics=[[s.strip() for s in m.split(',')] for m in measures.split('/')]
            spec=dict(fixed=fixed,group=group,repeat=repeat,arms=[left,right],metrics=metrics)
            if criterion in ('all_positive','positive_means'):spec['criterion']=criterion
            else:spec['decision']=criterion
            row['design']=spec
        else:row['text']=text
        claims.append(dict(row,kind=kind,support=refs))
        section=False
    result=dict(answer=answer or '引言与证据表已生成，尚待确认。',uncertainty=issues,status='completed' if answer else 'partial',
                changes=['按原稿顺序编排研究问题、文献证据和拟议研究，逐句保留选定原文。'],evidence=['sources.json'])
    return dict(sources=list(sources.values()),claims=claims,result=result,**({'han_range':limits} if limits else {}))

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description='List paper-specific paragraph and block references.')
    p.add_argument('files',nargs='+')
    p.add_argument('--find')
    p.add_argument('--page',action='append',type=int,default=[])
    p.add_argument('--select',action='append',default=[],help='Exact setting column and ordered comma-separated values. Use row= for named rows.')
    a=p.parse_args()
    listing(a.files,a.find,a.page,a.select)
