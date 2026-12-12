"""Build a queryable graph from paper-local facts, pairs, linear fits and cross-paper alignments."""
import argparse
from decimal import Decimal
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from papers import compact, load, excerpt
from publisher import matched, describe, section_for
from tool import need, edge_difference, run

def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n',encoding='utf8')

def build(spec, directory):
    # Keep two experiments from the same physical paper in separate scopes, sharing one source.
    import copy
    spec=copy.deepcopy(spec)
    indexed={}
    normalized=[]
    for paper in spec['papers']:
        file=(directory/paper['file']).resolve()
        if file.suffix.lower()!='.pdf' or 'studies' in paper:
            normalized.append(paper)
            continue
        if file not in indexed:
            indexed[file]=dict(paper,studies=[])
            normalized.append(indexed[file])
        indexed[file]['studies'].append(dict(paper,key=paper.get('key',paper['id'])))
    documents, boxes, nodes, seen = {}, {}, {}, {}
    owners={}
    explicit = {p['id']:p.get('entities',{}) for p in spec['papers']}
    edges, queries, links = [], [], []
    groups, refs, used = {}, {}, {}
    def edge(head, rel, tail, ev, scope, kind='原文陈述', polarity='肯定', **extra):
        e = dict(id='e'+str(len(edges)+1), to=tail, relation=rel, scope=scope,
                 polarity=polarity, evidence_type=kind, **ev, **extra)
        e['from']=head
        edges.append(e)
        return e
    def node(key, term, ev, typ='研究对象', aliases=()):
        if isinstance(term,str) and term.startswith('["') and term.endswith(']'):
            try:term=json.loads(term)
            except ValueError:pass
        if isinstance(term,str) and term in explicit.get(key,{}):
            typ,*aliases=explicit[key][term]
        if isinstance(term,list):
            term, typ, *aliases = term
        nkey = (key, term)
        if nkey not in seen:
            uid = key+':'+str(len(groups[key])+1)
            seen[nkey]=uid
            groups[key].append(uid)
            nodes[uid]=dict(id=uid,name=term,type=typ,aliases=list(aliases),**ev)
            refs[key+'/'+term]=uid
        else:
            n=nodes[seen[nkey]]
            if typ!='研究对象' and n['type']=='研究对象':
                n['type']=typ
            for alias in aliases:
                if alias not in n['aliases']:
                    n['aliases'].append(alias)
            if n['paragraph_id']!=ev['paragraph_id'] and ev not in n.setdefault('mentions',[]):
                n['mentions'].append(ev)
        return seen[nkey]
    for paper in normalized:
        sid = str(paper['id'])
        need(sid not in documents, f'duplicate source {sid}')
        source, boxes[sid] = load(directory/paper['file'],sid)
        for k in ('doi','title','authors','license'):
            if k in paper: source[k]=paper[k]
        for old in documents.values():
            doi = str(source.get('doi','')).strip().casefold()
            need(source['sha256']!=old['sha256'] or (paper.get('combined') and sid!=old['id']),
                 f'{sid}: repeated file. Use combined:true only for distinct IDs in a joint index')
            need(not doi or doi!=str(old.get('doi','')).strip().casefold(),f'{sid}: duplicate DOI')
        tables=matched(directory/paper["file"],source)
        documents[sid]=source
        used[sid]={}
        def cite(at,*values):
            ev=excerpt(source,boxes[sid],at,values)
            pid=ev['paragraph_id']
            used[sid][pid]=source['paragraphs'][pid]
            return ev
        for study in paper.get('studies',[paper]):
            key=study.get('key',sid)
            scope=study['scope']
            need(key not in groups and scope.strip(), f'give each study a distinct key and scope: {key}')
            groups[key]=[]
            owners[key]=sid
            support=[cite(a) for a in study.get('conditions',[])]
            start=len(edges)
            for row in study.get('facts',[]):
                at, h, rel, t, *options=row
                kind = options[0] if options else '原文陈述'
                polarity = options[1] if len(options)>1 else '肯定'
                ev=cite(at)
                content=ev['quote']
                if '#' not in str(at) and len(content)>270:
                    words=[z for z in re.findall(r'(?<![\d.])\d+\.\d+(?!\d)',str(t)) if z in content]
                    if words:ev=cite(at,*words)
                fact=edge(node(key,h,ev),rel,node(key,t,ev),ev,scope,kind,polarity)
                # Attach numeric table evidence when prose only states a bound. Store all candidates rather than choosing an ambiguous cell.
                claim=f'{h} {rel} {t}'
                printed=set(re.findall(r'(?<![\d.])\d+\.\d+(?!\d)',claim))
                if printed and tables:
                    candidates=[]
                    for tab in tables:
                        if ev['paragraph_id'] not in tab['cited_by']:continue
                        labels=tab['columns']
                        for row,vals in enumerate(tab['rows'],1):
                            if len(labels)!=len(vals):continue
                            for j,(c,v) in enumerate(zip(labels,vals),1):
                                if v.rstrip('%') not in printed:continue
                                candidates.append(dict(table_id=tab['table_id'],label=tab['label'],row=row,column=c,
                                    column_position=j,value=v,cells=vals,headers=labels,xml=tab['xml'],sha256=tab['sha256'],doi=tab['doi']))
                    if candidates:fact['table_matches']=candidates
            for at,tab,row,*cols in study.get('cells',[]):
                ev=cite(at)
                hits=[v for v in tables if tab in (v['label'],v['table_id']) and ev['paragraph_id'] in v['cited_by']]
                need(len(hits)==1, f'{sid} {at} {tab}: use one table cited here from the matching publisher XML')
                item=hits[0]
                n=int(row)
                need(1<=n<=len(item['rows']),f'{tab}: rows start at 1')
                cells=item['rows'][n-1]
                labels=item['columns']
                need(labels and len(cells)==len(labels), f'{tab}: inspect merged headers from the XML')
                context=' / '.join(c for c in cells if not re.fullmatch(r'[-+]?\d+(?:\.\d+)?%?',c))
                section=section_for(item,n)
                if section:context=section+' / '+context
                title=bool(n<len(item['rows']) and item['rows'][n]==labels and len(set(cells))==1)
                need(cells!=labels and not title, f'{tab}: choose a data row below the heading')
                if not cols:
                    # No requested subset. Retain all reported numeric cells, including zero.
                    cols=[header for header,v in zip(labels,cells)
                          if re.fullmatch(r'[-+]?(?:\d+(?:\.\d+)?|\.\d+)%?',v.strip())]
                    need(cols,f'{tab}: no plain numeric cells in row {n}. Select columns explicitly from {labels}')
                if len(cols)==1 and cols[0] not in labels and cols[0] in cells and len(set(labels))==len(labels):
                    cols=[c for c,v in zip(labels,cells) if re.fullmatch(r'[-+]?\d+(?:\.\d+)?%?',v)]
                    need(cols,f'{tab}: label identifies the row, specify the data columns')
                for column in cols:
                    need(labels.count(column)==1, f'{tab}: select a unique column from {labels}')
                    j=labels.index(column)
                    loc=dict(xml=item['xml'],sha256=item['sha256'],doi=item['doi'],table_id=item['table_id'],
                             label=tab,row=n,column=column,column_position=j+1,cells=cells,headers=labels,section=section)
                    val=cells[j]
                    h=node(key,column,ev,'表列对象')
                    t=node(key,[f'{column} · {tab} · {context} · {val}','原表值'],ev)
                    edge(h,'表格读数',t,ev,scope,'出版方原表',cell=loc,value=val,metric=context)
            for pair in study.get('pairs',[]):
                label, unit, origin, target=pair
                from papers import row_for_pair
                row_id=row_for_pair(source,boxes[sid],origin,target)
                if row_id:
                    old=origin[0]
                    if old not in {q['paragraph_id'] for q in support}:support.append(cite(old))
                    origin=[row_id,*origin[1:]]
                    target=[row_id,*target[1:]]
                    print(f'{sid}: {old} is a caption, both operands occur at {row_id}. Confirm row and column labels.')
                left, right=origin[:2],target[:2]
                l,r=str(origin[2]),str(target[2])
                kind=('分' if unit in ('score','points','分') else unit)
                if kind=='分' and re.search(r'(?i)\baccuracy\b|\berror rate\b|准确率|错误率|正确率',label) and max(Decimal(l),Decimal(r))>1 and not study.get('explicit_score'):
                    kind='%'
                if kind in ('%','percent') and re.search(r'(?i)(?<![a-z0-9])(F1|BLEU|ROUGE)(?![a-z0-9])',label):
                    need(study.get('explicit_percent'), f'{label}: use score unless the paper explicitly prints %')
                def reading(row, value):
                    at,name=row
                    ev=cite(at,value)
                    model=node(key,name,ev,'实验配置')
                    measure=node(key,[f'{name} · {label} {value}{kind}','观测值'],ev)
                    edge(model,'测得'+label,measure,ev,scope,'原表读数',value=value,unit=kind,metric=label)
                    return model,ev
                h,a=reading(left,l)
                t,b=reading(right,r)
                op=dict(reference=dict(name=left[1],value=l),target=dict(name=right[1],value=r),unit=kind)
                e=edge(h,'比较'+label,t,b,scope,'同一指标相减',difference=op,reference_evidence=a,metric=label)
                calc=edge_difference(e)
                dunit='个百分点' if calc['difference_unit']=='pp' else kind
                e['value']=f"{right[1]} {r}{kind} − {left[1]} {l}{kind} = {calc['target_minus_reference']} {dunit}"
            for fit in study.get('fits',[]):
                # A printed regression and an author-stated intercept are different claims.
                at, x, y, slope, intercept, unit, *stated=fit
                m=Decimal(str(slope))
                b=Decimal(str(intercept))
                ev=cite(at,str(slope).lstrip('+-'),str(intercept).lstrip('+-'))
                h=node(key,x,ev,'输入量')
                t=node(key,y,ev,'输出量')
                edge(h,'线性拟合',t,ev,scope,'印刷系数',value=f'{y} = {m} × {x} {b:+}',slope=str(m),intercept=str(b))
                if stated:
                    at2, value=stated
                    other=cite(at2,str(value))
                    n=node(key,[f'报告的零点 {value} {unit}','报告值'],other)
                    edge(h,'作者报告零点',n,other,scope,'原文报告',value=f'{value} {unit}')
                if m:
                    zero=-b/m
                    n=node(key,[f'复算零点 {zero} {unit}','复算值'],ev)
                    edge(h,'按印刷系数求零点',n,ev,scope,'推算',value=f'−({b}) ÷ {m} = {zero} {unit}',
                         reported_matches=zero==Decimal(str(value)) if stated else None,
                         arithmetic=dict(slope=str(m),intercept=str(b),zero=str(zero),unit=unit))
            for e in edges[start:]:
                e.update(study=key,condition_evidence=support)
            need(len(edges)>start,f'{key}: add facts, pairs or fits')
            queries.append(dict(id=key,study=key,expected_sources=[sid]))
    resolved=[]
    for item in spec.get('links',[]):
        ends=[]
        for field,pos,title in [('left','a','h'),('right','b','t')]:
            label=item[field]
            sid=owners.get(label,label)
            if sid not in documents:
                raise ValueError(f'X: unknown paper {sid}, use a P source ID from {list(documents)}')
            ev=excerpt(documents[sid],boxes[sid],item[pos])
            pid=ev['paragraph_id']
            used[sid][pid]=documents[sid]['paragraphs'][pid]
            term=item[title]
            if item['left']==item['right'] and item['h']==item['t']:
                # Comparing two occurrences within the same study. Keep the original name
                # searchable without merging occurrences or asserting they differ semantically.
                term=[f'{term} @ {pid}','原文中的一次提及',term]
            ends.append((node(label,term,ev),ev))
        if ends[0][0]==ends[1][0]:
            raise ValueError(f"X: {item['left']} {item['h']} resolves to the same passage twice. Label each condition in its entity name or use F for a single observation.")
        resolved.append((*ends,item['decision'],item['why']))
    for a,b,decision,why in spec.get('align',[]):
        need(a in refs and b in refs, f'align needs key/name. Available: {list(refs)}')
        h,t=refs[a],refs[b]
        u,v=nodes[h],nodes[t]
        def evidence(n):
            return {k:n[k] for k in ('source_id','paragraph_id','location','quote','pdf_pages','bbox') if k in n}
        resolved.append(((h,evidence(u)),(t,evidence(v)),decision,why))
    for (h,left_ev),(t,right_ev),decision,why in resolved:
        need(h!=t and why.strip(), 'supply two distinct entities and an alignment reason')
        e=edge(h,decision,t,left_ev,why,'跨证据判断',second_evidence=right_ev,
               study='@align',value=why)
        links.append(dict(edge=e['id'],left=h,right=t,decision=decision,reason=why))
    if links:
        queries.append(dict(id='alignment',study='@align',expected_edges=[x['edge'] for x in links]))
    queries.extend(spec.get('queries',[]))
    for sid,s in documents.items():
        s['paragraphs']=used[sid]
    return dict(sources=list(documents.values()),nodes=list(nodes.values()),edges=edges,
                alignment=links,queries=queries,uncertainty=spec.get('uncertainty',[]),answers=spec.get('answers',[]))

def render(g):
    actual=run(g)
    out=['# 查询结果','']
    for answer in g.get('answers',[]):out.extend([answer,''])
    for q,r in actual['query_results'].items():
        out.extend(['## '+q,''])
        seen=set()
        for hit in r['hits']:
            e=hit['edge']
            if e['scope'] not in seen:
                out.extend([e['scope'],''])
                seen.add(e['scope'])
                out.extend(['- 条件依据 '+x['location']+'　'+x['quote'] for x in e.get('condition_evidence',[])])
            loc=[e[k]['location'] for k in ('reference_evidence',) if k in e]+[e['location']]
            if 'second_evidence' in e: loc.append(e['second_evidence']['location'])
            s=f"{hit['source']['name']}　{e['relation']}　{hit['target']['name']}"
            if 'value' in e and e['value']!=e['scope'] and '测得' not in e['relation']:s+='　'+str(e['value'])
            if 'cell' in e:
                c=e['cell']
                loc.append(f"{c['xml']} {c['table_id']} row {c['row']} {c['column']}")
            out.append(f"- {e['id']}　{s}（{e['polarity']}，{e['evidence_type']}，{' / '.join(loc)}）")
            if e.get('reported_matches') is False:
                out.append('  原文报告与印刷系数复算有差异，保留两项读数。')
        if not r['hits']:out.append('所选关系中没有命中。')
        if r['review']:out.append(str(r['review']))
        out.append('')
    out.extend(['- '+s for s in g.get('uncertainty',[])])
    out.extend(['','在图谱目录运行 python3 query.py --check --summary 和 python3 replay/check_import.py。'])
    return '\n'.join(out)+'\n'

def evidence_rows(g):
    """A compact index to the exact evidence behind one claim or a cross-paper comparison."""
    names={n['id']:n['name'] for n in g['nodes']}
    def snippet(fact,terms):
        raw=compact(fact.get('quote',''))
        if len(raw)<=175:return raw
        hits=[raw.find(a) for a in terms if a in raw]
        offset=max(0,min(hits)-68) if hits else 0
        return ('…' if offset else '')+raw[offset:offset+175]+('…' if offset+175<len(raw) else '')
    yield ['关系编号','主语','关系','宾语','结果','依据','出处','原文节选']
    for e in g['edges']:
        obj=names[e['to']]
        values=[obj,str(e.get('value',''))]
        terms=re.findall(r'(?<![\d.])\d+\.\d+(?!\d)',' '.join(values))
        records=[('主证据',e)]
        for sub,label in [('reference_evidence','参照'),('second_evidence','另一篇')]:
            if sub in e:records.append((label,e[sub]))
        for purpose,fact in records:
            yield [e['id'],names[e['from']],e['relation'],*values,purpose,fact['location'],snippet(fact,terms)]
        for cell in ([e['cell']] if 'cell' in e else e.get('table_matches',[])):
            yield [e['id'],names[e['from']],e['relation'],*values,'表中读数' if 'cell' in e else '同值候选',
                   f"{cell['xml']} {cell['table_id']} row {cell['row']} {cell['column']}",
                   str(cell['cells'][cell['column_position']-1])]

def replace_report(result,obj,reviewed,work,announce=print):
    # Leave a draft entered by hand intact until the operator finalizes this case.
    import hashlib
    if result.exists():
        raw=result.read_bytes()
        prior=json.loads(raw)
        if prior.get('case_id')!=obj['case_id']:
            raise ValueError('Choose a separate output folder for this case.')
        if prior==obj:return True
        manual=prior.get('changes')!=obj['changes'] or set(prior)!=set(obj)
        if manual and not reviewed:
            announce('Manual draft retained. Put final text in A and U records. Rerun with --reviewed to archive the draft and regenerate the report.')
            return False
        if manual:
            name='previous-result-'+hashlib.sha256(raw).hexdigest()[:16]+'.json'
            backup=work/name
            if not backup.exists():
                with backup.open('xb') as stream:stream.write(raw)
            if backup.read_bytes()!=raw:raise ValueError('Previous report could not be preserved.')
            announce('Previous report retained in',backup)
            # Keep extensions and any still-present, independently authored attachments.
            for k in set(prior)-set(obj):obj[k]=prior[k]
            for name in prior.get('artifacts',[]):
                if not isinstance(name,str):continue
                path=(result.parent/name).resolve()
                if (not Path(name).is_absolute() and '..' not in Path(name).parts
                    and path.is_relative_to(result.parent.resolve()) and path.is_file()
                    and path!=result.resolve() and name not in obj['artifacts']):
                    obj['artifacts'].append(name)
    with TemporaryDirectory(dir=result.parent) as tmp:
        staged=Path(tmp)/'result.json'
        dump(staged,obj)
        staged.replace(result)
    return True

def stage(args,g):
    """Write a deliverable for a single case, using actual files and the author-supplied synopsis."""
    from check_output_contract import validate
    case=json.loads(args.case.read_bytes())
    folder=args.output.resolve()
    base=folder.parent if folder.name=='graph' else folder
    graph_dir=folder.relative_to(base)
    result=base/'result.json'
    values=g.get('answers',[])
    files=[(graph_dir/f).as_posix() for f in ('answer.md','evidence.tsv','graph.json','nodes.json','edges.json',
        'query.py','query-results.json','tool.py','graph.sqlite','import-counts.json','import-command.txt',
        'replay/check_import.py','replay/import_graph.py','replay/run.py','replay/tool.py') if (folder/f).is_file()]
    evidence=[(graph_dir/k).as_posix() for k in ['graph.json','query-results.json','import-counts.json']]
    summary=f"图谱包含 {len(g['nodes'])} 个节点、{len(g['edges'])} 条关系，执行了 {len(g['queries'])} 项查询。"
    if args.reviewed and values and not g['edges']:raise ValueError('No relations. Check the study facts.')
    obj=dict(case_id=case['case_id'],artifacts=files,answer=((summary+'\n'+'\n'.join(values)) if values else '') or '已生成证据图和查询结果，尚待作者补充答案。',
             evidence=evidence,uncertainty=list(g.get('uncertainty',[])),
             changes=['按原文编号建立关系并执行查询，在同一数据库导入两次。'],
             status='completed' if args.reviewed and values and len(g['queries'])>=3 else 'partial')
    errors=validate(case,obj)
    if errors:
        print('Write the remaining case fields directly:', errors[:4])
        print('Generated files:',files)
        return
    if not replace_report(result,obj,obj['status']=='completed',args.input.resolve().parent):return
    print(result,obj['status'])
    if obj['status']=='partial' and values and len(g['queries'])>=3 and not args.reviewed:
        print('This is a draft. After checking the original evidence and answering each question, rerun the export with --reviewed. A missing published confidence interval alone does not make an answer incomplete.')

def prepare(work, paths):
    """Put the paper's own block IDs next to the passages, without copying a line of PDF prose by hand."""
    work=Path(work)
    work.parent.mkdir(exist_ok=True,parents=True)
    books=[]
    plan=[]
    ids=set()
    for pos,path in enumerate(paths,1):
        path=Path(path).resolve()
        source,_=load(path)
        sid=source['id']
        if sid in ids:raise ValueError(f'{sid} is repeated. Choose one file per paper.')
        ids.add(sid)
        dest=work.with_name(f'{work.stem}-{pos:02}.rows')
        rows=[f'{pid}\t{compact(text)}' for pid,text in source['paragraphs'].items()]
        books.append((dest,rows))
        plan.extend([f'# {dest.name}  每一行左边是原段编号。把下行最后一项换成研究条件。',f'P|{sid}|{path.as_posix()}|研究条件'])
        xml=[]
        for item in matched(path,source):
            xml.append('、'.join(item['cited_by'])+' '+str(item['xml']))
            lines=list(describe(item))
            xml.extend(lines)
            # Show the table with the citing paragraph, even when the prose only reports bounds.
            key='、'.join(item['cited_by'])
            print(sid,key,lines[0][:126])
            print(lines[1])
            examples=[s for s in lines[2:] if '行内最大值' in s] or lines[2:4]
            for line in examples[:8]:print(line[:210])
            for pid in item['cited_by']:
                if pid not in source['paragraphs']:continue
                offset=list(source['paragraphs']).index(pid)
                rows[offset]+=f"  [原表另见 {dest.with_suffix('.tables').name}，{item['label']}]"
        if xml:books.append((dest.with_suffix('.tables'),xml))
        print(dest.name,sid,source.get('doi',''),source.get('title',''),len(rows),'blocks')
        print('  ',rows[0][:114])
    books.append((work,plan))
    kept=[str(path) for path,_ in books if path.exists()]
    if kept:raise FileExistsError('Use the existing sheets or choose a new work filename: '+', '.join(kept))
    for path,lines in books:
        with path.open('x',encoding='utf8') as stream:
            stream.write('\n'.join(lines)+'\n')
        print(path,len(lines))
    print('Edit only',work.name,'using P, F, X, A and U. Export with study.py. Leave .rows and .tables in this directory.')
    print('Search *.rows for concepts or readings. Keep the original ID in column one. Use *.tables for publisher cells. One short F record per relation, without inline quotes.')

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('input',type=Path)
    cli.add_argument('output',nargs='?',type=Path)
    cli.add_argument('--show', action='store_true')
    cli.add_argument('--prepare',nargs='+',type=Path,help='article files, one per source. Input is the new study.txt path.')
    cli.add_argument('--pages',nargs='+',type=int,default=[])
    cli.add_argument('--find',help='case-insensitive regular expression')
    cli.add_argument('--source')
    cli.add_argument('--repeat-import',action='store_true',help='Already on by default')
    cli.add_argument('--entry',action='store_true')
    cli.add_argument('--case',type=Path,help='Create result.json when the case provides a compatible contract')
    cli.add_argument('--reviewed',action='store_true',help='The operator has checked the answers, sources and remaining limitations')
    args=cli.parse_args()
    if args.prepare:
        prepare(args.input,args.prepare)
        return
    if args.show:
        s,_=load(args.input,args.source,args.pages)
        print(s['id'],s.get('doi',''),s.get('title',''),len(s['paragraphs']))
        selected=set()
        for pid,text in s['paragraphs'].items():
            if not args.find or re.search(args.find,compact(text),re.I):
                selected.add(pid)
                print(pid,compact(text))
        for item in matched(args.input,s):
            if not selected.intersection(item['cited_by']):continue
            print('XML',item['xml'],'J 行依据',item['cited_by'])
            for row in list(describe(item))[:14]:print(row)
            if len(item['rows'])>12:print('前 12 行，完整数据见',item['xml'])
        print('Use a data row ID for D, the associated caption for C. Write the research records and the A answer in study.txt.')
        return
    if args.output is None:cli.error('supply a graph output directory')
    from records import parse
    raw=args.input.read_text(encoding='utf-8-sig')
    plan=json.loads(raw) if raw.lstrip().startswith('{') else parse(raw)
    g=build(plan,args.input.resolve().parent)
    result=render(g)
    with TemporaryDirectory() as tmp:
        p=Path(tmp)/'prepared.json'
        dump(p,g)
        subprocess.run([sys.executable,'-B',Path(__file__).with_name('deliver_graph.py'),p,
                        args.output,'--repeat-import']+(['--entry'] if args.entry else []),check=True)
    (args.output/'answer.md').write_text(result,encoding='utf8')
    import csv
    with (args.output/'evidence.tsv').open('w',encoding='utf8',newline='') as stream:
        csv.writer(stream,delimiter='\t',lineterminator='\n').writerows(evidence_rows(g))
    print(len(g['nodes']),'nodes,',len(g['edges']),'edges,',len(g['queries']),'queries')
    for name,hits in run(g)['query_results'].items():
        print(name,len(hits['hits']),'hits',', '.join(hit['edge']['id'] for hit in hits['hits']))
    print('Use evidence.tsv for a short source-by-source review. Full details are in graph.json. Each export already replays queries and imports twice.')
    print(args.output/'answer.md')
    if args.case:stage(args,g)

if __name__=='__main__':
    main()
