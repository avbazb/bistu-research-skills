"""Build a portable graph from short, source-aligned rows."""
import argparse,json,subprocess,sys
from pathlib import Path
from tempfile import TemporaryDirectory
from tool import run


def graph(text,paths):
    data=dict(sources=[dict(id=k,text_path=str(path.resolve()),physical_page_markers=True) for k,path in paths.items()],
              nodes=[],edges=[],queries=[])
    for i,line in enumerate(text.splitlines(),1):
        if not line.strip() or line.startswith('#'):continue
        try:
            kind,*fields=[x.strip() for x in line.split('|')]
            if kind=='Q':
                q,relation,source=fields
                request={}
                if relation:request['relation']=relation.split(',')
                if source:
                    if source not in paths:raise ValueError('unknown source ID')
                    request['source_id']=source
                if not request:raise ValueError('use at least one filter')
                data['queries'].append(dict(id=q,query=request))
                continue
            key,source,a,b,*items=fields
            if source not in paths:raise ValueError('unknown source ID')
            item=dict(id=key,source_id=source,quote_lines=[int(a),int(b)])
            if kind=='N':
                name,group,*aliases=items
                if not name or not group:raise ValueError('provide a name and type')
                data['nodes'].append(dict(item,name=name,type=group,aliases=[v for v in aliases if v]))
            elif kind=='R':
                name,group,relation,value,unit,scope,polarity,evidence_type,*aliases=items
                if not all(items[:8]):raise ValueError('empty observation field')
                val_id=key+'-value'
                data['nodes'].extend([dict(item,name=name,type=group,aliases=aliases),
                                     dict(item,id=val_id,name=value,type=unit)])
                data['edges'].append({**item,'id':key+'-edge','from':key,'to':val_id,'relation':relation,
                                      'scope':scope,'polarity':polarity,'evidence_type':evidence_type})
            elif kind=='E':
                start,relation,end,scope,polarity,evidence_type=items
                if not all(items):raise ValueError('empty edge field')
                data['edges'].append({**item,'from':start,'relation':relation,'to':end,'scope':scope,
                                      'polarity':polarity,'evidence_type':evidence_type})
            else:raise ValueError('expected N, E, R or Q')
        except ValueError as exc:raise ValueError(f'line {i}: {exc}') from exc
    if not all(data.values()):raise ValueError('include sources, nodes, edges and at least one query')
    run(data)
    return data


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('rows',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--source',nargs=2,action='append',required=True,metavar=('ID','TEXT'))
    p.add_argument('--repeat-import',action='store_true')
    a=p.parse_args()
    paths={k:Path(v) for k,v in a.source}
    if len(paths)!=len(a.source):p.error('repeated source ID')
    try:data=graph(a.rows.read_text(encoding='utf-8-sig'),paths)
    except (ValueError,OSError) as e:p.error(str(e))
    with TemporaryDirectory() as temp:
        source=Path(temp)/'source.json'
        source.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
        subprocess.run([sys.executable,'-B',Path(__file__).with_name('deliver_graph.py'),source,a.output,
                        *(['--repeat-import'] if a.repeat_import else [])],check=True)
    result=json.loads((a.output/'query-results.json').read_bytes())
    print(json.dumps({key:len(q['hits']) for key,q in result['query_results'].items()},ensure_ascii=False))


if __name__=='__main__':main()
