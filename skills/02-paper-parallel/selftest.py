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
    check(run(data)['covered']==1,'one aligned paragraph')
    data['source'][0]['text']='The effect may be as large as 3.2 percentage points.'
    data['draft'][0]['text']='效果为 3.2%。'
    flags=run(data)['review']
    check(any('check quantity and unit' in row for row in flags),'percentage points changed to percent')
    check(any('uncertain' in row for row in flags),'loss of qualification flagged')
    data['draft']=[]
    check(run(data)['covered']==0,'missing segment reduces coverage')

from linear_check import calculate
line=calculate('0.5','-2','10','4.1')
check(line['zero_of_displayed_line']=='4' and not line['matches_at_reported_precision'],'printed intercept checked independently')
check(line['y']=='3.0' and line['ratio_y_over_x']=='0.3','slope kept separate from ratio')

from locate import CAP as header_pattern, key as header_label
candidates="TABLE VII: Results\nTable IV shows the evidence.\nFig. ix. Views\n表 S2：数据\nTable is part of the appendix.\nTable IIX: bad\nFigure 2.4: Panels"
check([header_label(m) for m in header_pattern.finditer(candidates)]==['Table VII','Figure IX','Table S2','Figure 2.4'],'Roman and appendix captions separated from prose')

from check_output_contract import ambiguous_actions
check(len(ambiguous_actions('操作者不得接触输入数据。两次运行必须一致。'))==2 and not ambiguous_actions('操作者将原始文件交给程序，不改动文件。'),'distinguish reading from modifying and identify scope of agreement')

with TemporaryDirectory() as tmp:
    out=Path(tmp)/'book'
    from passages import compose
    import io,contextlib
    with contextlib.redirect_stdout(io.StringIO()):compose(json.loads((here/'scope.json').read_bytes()),here,out)
    pairs=json.loads((out/'pairs.json').read_bytes())
    check(pairs[1]['source']=='It saved each reading.' and pairs[1]['translation']=='扫描仪逐次保存读数。','context-bound actor and exact source span')
    check(pairs[0]['location'][0]['sentences']==[1,2] and '每只样盘' in pairs[0]['translation'],'one source location per translated passage')

    from passages import markup
    draft=markup((here/'scope.md').read_text('utf8'))
    check(draft['segments'][1][2]['It']=='扫描仪' and draft['segments'][0][0]=='t1:1-2','readable manuscript carries actor and source range')

    from passages import outline
    with contextlib.redirect_stdout(io.StringIO()):
        outline(here/'scope.txt',['t1:1-2','t1:3'],out/'draft.md')
        compose(draft,here,out)
    check(('@t1:1-2' in (out/'draft.md').read_text('utf8')) and '扫描仪逐次保存读数' in (out/'zh.md').read_text('utf8'),'outline and resolved actor appear in the correct locations')
    from passages import related
    d=markup('@source scope.txt\n@t1 测量项目\n- 高度\n- 宽度')
    check(d['segments'][0][1].splitlines()==['测量项目','- 高度','- 宽度'],'keep real list breaks in the export and the bilingual record')
    clauses=['y = 0.43x − 0.67','The slope is 0.43.','Another result is 10.43.','Reported slope 0.43']
    records={f't{n}':({'text':s,'paragraph':n},[s]) for n,s in enumerate(clauses,1)}
    refs=related(records,[records['t4'][0]])
    check({r[1] for r in refs}=={'t1','t2'} and '0.67' in refs[0][3],'recover supporting equation without substring matches or source duplication')

from language import review_pairs
def scope_hits(line):
    return [row for row in review_pairs([dict(id='x',source='The estimate fell.',draft=line)]) if 'universal' in row]
check(not any(scope_hits(line) for line in ['平均误差降低。','均值降低。','均方误差降低。','分布不均匀。','类别均衡。']),'separate statistical terminology from a universal claim')
check(all(scope_hits(line) for line in ['各组估计均降低。','所有估计均降低。','两次观察均为正。']),'retain genuine scope changes')
