"""Run a small offline example and a counterexample without editing project files."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.dont_write_bytecode = True
from tool import run

here = Path(__file__).resolve().parent
data = json.loads((here / "example.json").read_bytes())


def check(condition, message):
    if not condition:
        raise AssertionError(message)
    print("PASS", message)


def command(script, *args, success=True):
    proc = subprocess.run([sys.executable, "-B", str(here / script), *map(str,args)],
                          capture_output=True, text=True, encoding="utf8", errors="replace")
    if (proc.returncode == 0) != success:
        raise RuntimeError(proc.stdout[-250:] + proc.stderr[-300:])
    return proc.stdout


with TemporaryDirectory() as temporary:
    work = Path(temporary)
    import shutil
    source=work/'export'
    command('deliver_graph.py',here/'example.json',source,'--repeat-import')
    moved=work/'moved'
    shutil.copytree(source,moved)
    command(moved/'query.py','--check')
    command(moved/'replay/check_import.py')
    passes=json.loads((moved/'import-counts.json').read_bytes())['passes']
    check([v['inserted'] for v in passes]==[3,0],'portable query and duplicate import')
    (moved/'edges.json').write_text('[]',encoding='utf8')
    command(moved/'query.py','--check',success=False)
    check(True,'divergent copy detected')

    from tool import pin
    item={"quote":"Average speed 3 km/h"}
    src={"A":{"lines":["PAGE 1","Average speed","3 km/h"]}}
    check(pin(item,src).get("quote_lines")==[2,3],"unique full lines recovered")
    check(pin(item,dict(src,B=src['A']))==item,"duplicate excerpt left for disambiguation")
    text=work/'a.txt'
    text.write_text("PAGE 1\nSensor B speed 3 km/h\n",encoding="utf8")
    rows=work/'input.txt'
    rows.write_text("R|m|A|2|2|Sensor B|instrument|speed|3 km/h|velocity|indoor|yes|observed\nQ|q|speed|A\n",encoding='utf8')
    command("rows.py",rows,work/'compact','--source','A',text,'--repeat-import')
    command(work/'compact/query.py','--check')
    check(len(json.loads((work/'compact/nodes.json').read_bytes()))==2,'one observation builds two linked nodes')

    from crosspage import review as page_review
    src={'sample.pdf':{'Table 12':[{'page':4}]}}
    check(page_review('Table~12, physical page~9.',src) and not page_review('Table~12, physical page~4.',src),'wrong physical page detected')

from crosspage import review as review_locations
tables={'paper.pdf':{'Table 1':[{'page':2}],'Table 2':[{'page':3}]}}
check(not review_locations('Table 1的对照实验设置与所有数据，物理页2；Table 2，物理页3。',tables),'adjacent citations stay in their own clauses')
records=[{'location':'physical PDF page 9'},{'caption':'Table 2','location':'physical PDF page 3'}]
check(not review_locations(json.dumps(records),tables),'unrelated records kept separate')
records[1]['location']='physical PDF page 5'
check([w['written'] for w in review_locations(json.dumps(records),tables)]==['physical PDF page 5'],'wrong page inside record detected')

from locate import CAP as header_pattern, key as header_label
candidates="TABLE VII: Results\nTable IV shows the evidence.\nFig. ix. Views\n表 S2：数据\nTable is part of the appendix.\nTable IIX: bad\nFigure 2.4: Panels"
check([header_label(m) for m in header_pattern.finditer(candidates)]==['Table VII','Figure IX','Table S2','Figure 2.4'],'Roman and appendix captions separated from prose')

with TemporaryDirectory() as tmp:
    root=Path(tmp)
    command('deliver_graph.py',here/'example.json',root/'first'/'database','--entry')
    shutil.copytree(root/'first',root/'another')
    check('Nodes:' in command(root/'another'/'query.py'),'top level query remains portable after renaming root')
    (root/'another'/'query.py').write_text('# user',encoding='utf8')
    command('deliver_graph.py',here/'example.json',root/'another'/'database','--entry',success=False)
    check((root/'another'/'query.py').read_text()=='# user','existing custom entry preserved')

with TemporaryDirectory() as tmp:
    out=Path(tmp)/'evidence'
    command('study.py',here/'studies.json',out)
    command(out/'query.py','--check')
    command(out/'replay/check_import.py')
    g=json.loads((out/'graph.json').read_bytes())
    check(len(g['nodes'])==10 and len(g['edges'])==9 and len(g['queries'])==3,'two studies and cross-paper query')
    edge=g['edges'][-1]
    check(edge['source_id']!=edge['second_evidence']['source_id'] and edge['paragraph_id']==edge['second_evidence']['paragraph_id'],'local paragraph IDs do not merge sources')
    check('0.9 分' in g['edges'][-2]['value'] and any(e.get('reported_matches') is False for e in g['edges']),'score difference and printed zero kept distinct')

    second=Path(tmp)/'records'
    command('study.py',here/'study.txt',second)
    check(json.loads((second/'graph.json').read_bytes())==g, 'one record per line gives the same evidence as the JSON example')
    import csv
    with (second/'evidence.tsv').open(encoding='utf8',newline='') as f:
        rows=list(csv.reader(f,delimiter='\t'))[1:]
    check({r[0] for r in rows}=={e['id'] for e in g['edges']} and all(len(r)==8 and r[6] and r[7] for r in rows),'compact record for every relation, with a location and quote')
    check({'另一篇','参照'}<={r[5] for r in rows},'cross-paper matches and within-paper differences retain both evidence sources')

from publisher import matched
with TemporaryDirectory() as t:
    path=Path(t)/'source.json'
    src={'id':'a','doi':'10.0000/test','paragraphs':{'p7':'Table 1 reports scores for both settings.'}}
    path.write_text(json.dumps(src),encoding='utf8')
    xml=path.with_suffix('.xml')
    xml.write_text('''<article><front><article-meta><article-id pub-id-type="doi">10.0000/test</article-id></article-meta></front>
    <body><sec><table-wrap id="t01"><label>Table 1</label><alternatives><table>
    <thead><tr><th>Day</th><th>Site</th><th>A</th><th>B</th></tr></thead>
    <tbody><tr><td rowspan="2">Mon</td><td>West</td><td>0.71</td><td>0.72</td></tr>
    <tr><td>East</td><td>0.76</td><td>0.79</td></tr></tbody></table></alternatives></table-wrap></sec></body></article>''',encoding='utf8')
    check(matched(path,src)[0]['rows'][1]==['Mon','East','0.76','0.79'],'publisher table retains the rowspan context')
    from study import evidence_rows
    cell=dict(xml=path.name,table_id='t01',row=2,column='A',column_position=3,cells=['Mon','East','0.76','0.79'])
    report=dict(nodes=[dict(id='a',name='sensor'),dict(id='b',name='reading')],edges=[
        dict(id='e1',relation='table reading',cell=cell,location='p7',quote='See Table 1.',to='b',**{'from':'a'})])
    check(list(evidence_rows(report))[-1][-1]=='0.76','the table evidence index reads exact cells by column, even without a duplicate value field')
    check(not matched(path,dict(src,doi='10.0000/other')),'publisher table must belong to this article')

from papers import row_for_pair
src={'paragraphs':{'p1b1':'Model 72.3 68.4','p1b2':'Table 4. Test error','p2b1':'Model 72.3 68.4'}}
boxes={k:{'pdf_pages':[int(k[1])],'bbox':[40,55,155,68]} for k in src['paragraphs']}
pair=(['p1b2','X','72.3'],['p1b2','Y','68.4'])
check(row_for_pair(src,boxes,*pair)=='p1b1','pair bound to nearby row instead of caption')
boxes['p2b1']['pdf_pages']=[1]
check(row_for_pair(src,boxes,*pair) is None,'two rows with both operands remain unresolved')

from study import prepare
from papers import excerpt,load
import tempfile,io,contextlib
with tempfile.TemporaryDirectory() as tmp:
    base=Path(tmp)
    paper=base/'a.json'
    paper.write_text(json.dumps({'source_id':'one','paragraphs':{'p7':'Method.','p29':'Outcome 6.5.'}}),encoding='utf8')
    with contextlib.redirect_stdout(io.StringIO()):prepare(base/'study.txt',[paper])
    src,boxes=load(paper)
    check((base/'study-01.rows').read_text('utf8').splitlines()[1]=='p29\tOutcome 6.5.','generated evidence sheet retains nonconsecutive article IDs')
    check(excerpt(src,boxes,'L2')==excerpt(src,boxes,'p29') and excerpt(src,boxes,'L2')['paragraph_id']=='p29','row shortcut resolves to the original paragraph and evidence')

from study import replace_report
from records import parse
with TemporaryDirectory() as tmp:
    d=Path(tmp)
    out=d/'output'
    out.mkdir()
    file=out/'result.json'
    file.write_text(json.dumps(dict(case_id="demo",artifacts=["work/manual.txt","author.md"],answer="my draft",changes=["author"])),'utf8')
    prev=file.read_bytes()
    (out/'author.md').write_text('caption','utf8')
    new=dict(case_id="demo",artifacts=["data.tsv"],answer="final text",changes=["automatic"])
    (out/'data.tsv').write_text('x','utf8')
    check(not replace_report(file,new,False,d,lambda *a:None) and file.read_bytes()==prev,"preserve handwritten draft before final review")
    check(replace_report(file,new,True,d,lambda *a:None) and next(d.glob("previous-result-*.json")).read_bytes()==prev,"archive previous hand-edited version on explicit final review")
    check(json.loads(file.read_bytes())["artifacts"]==["data.tsv","author.md"],"retain real extra attachments without leaking work paths")
    check(parse("P|trial|trial.json|validation\nJ|p1|Data|3")["papers"][0]["cells"]==[["p1","Data","3"]],"whole table row selected without copying column names")
