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
    check(run(data)['clean']==data['draft'][0]['text'],'selected revision reconstructs the draft')
    data['current']=[dict(data['source'][0],text='用户自行修改的内容')]
    check(run(data)['clean']=='用户自行修改的内容','manual change retained')
    data['source'][0]['text']='A may be associated with B.'
    data['draft'][0]['text']='A causes B.'
    flags=run(data)['review']
    check(all(any(key in item for item in flags) for key in ['association','causal','uncertain']),'causal upgrade and lost hedge flagged')

    from linear_check import calculate
    line=calculate("0.3","-1.4","10","4.6")
    check(not line["matches_at_reported_precision"] and line["y_at_reported_zero"]=="-0.02","rounded input discrepancy exposed")
    check(line['ratio_y_over_x']=='0.16' and line['change_per_x']=='0.3','slope distinguished from total ratio')

    from editor_check import review as editorial
    sentence="记录准确率和错误率的配对差，比较增益方向。"
    check(editorial(sentence) and not editorial(sentence+"准确率用新减旧，错误率用旧减新，正值为改善。"),"opposing metric directions need a sign convention")

from editor_check import review as inspect_prose
check(any(x['text']=='review_scope' for x in inspect_prose('这两组相差4，不足以断言所有产品都不同。')),'rebuttal checked for redundancy')
check(not inspect_prose('同批次样品中，处理组的均值比参照组低4克。'),'specific observation kept')

check(any(v['text']=='quantifier_scope' for v in inspect_prose('用量均为25毫升，甲和乙生长良好，未加药的丙长势较弱。')),'shared condition and exception in same sentence flagged')
check(not inspect_prose('丙组未加药。甲组和乙组的用量均为25毫升。'),'explicit scope accepted')

from locate import CAP as header_pattern, key as header_label
candidates="TABLE VII: Results\nTable IV shows the evidence.\nFig. ix. Views\n表 S2：数据\nTable is part of the appendix.\nTable IIX: bad\nFigure 2.4: Panels"
check([header_label(m) for m in header_pattern.finditer(candidates)]==['Table VII','Figure IX','Table S2','Figure 2.4'],'Roman and appendix captions separated from prose')

from paired_changes import report as evaluate_changes
examples=[dict(name='Arm-1',before='2.3',after='3.0',better='higher',unit='%'),dict(name='Arm-10',before='1.0',after='0.2',better='lower',unit='s',show_gain=True)]
values=evaluate_changes(examples,'Arm-10的时间从1秒降至0.2秒。')
check([x['improvement'] for x in values]==['0.7','0.8'] and values[0]['difference_unit']=='百分点','different metric directions use their own sign')
check([x['review'] for x in values]==[['name_absent'],['check_gain']],'similar names and omitted change detected')
check(not any(v['review'] for v in evaluate_changes(examples,'Arm-1由2.30%提高到3%。Arm-10从1.0秒降到0.20秒，缩短0.8秒。')),'accepted pairs located in the same sentence')

from editor_check import review as review_count
check(any(v['text']=='verify_list' for v in review_count('三种处理的用时均低于2.5秒。A与B分别为1.0和2.1。')),'full-set claim sent to inventory check')
check(not any(v['text']=='verify_list' for v in review_count('三种处理中仅列A和B，分别为1.0和2.1秒。')),'explicit subset recognized')

from table_view import find_tables,compact
tokens=[]
for y,a,b in [(10,'in-out','out-in'),(22,'5.20','6.10'),(34,'5.30','6.30'),(96,'east','west'),(108,'8.40','8.50'),(120,'9.40','9.60')]:
    label='Key' if y in (10,96) else 'Left' if y in (22,108) else 'Right'
    for x,v in [(20,label),(80,a),(120,b)]:tokens.append((x,y,x+10,y+5,v))
tables=find_tables(tokens)
check(len(tables)==2 and tables[0]['rows'][1]['values']['out-in']=='6.30','opposite directions identified by position')
test=compact([dict(page=1,**t) for t in tables])
check(len(test['look_for_same_condition_across_tables'])==2,'repeated objects in differently labeled tables found')
tokens=[q for q in tokens if q[4]!='6.30']
check(not any('in-out' in t['columns'] for t in find_tables(tokens)),'incomplete numeric row not silently shifted')

import tempfile
from pathlib import Path
from locate import across
with tempfile.TemporaryDirectory() as td:
    import fitz
    src=Path(td)/'study.pdf'
    with fitz.open() as doc:
        doc.new_page().insert_text((30,55),'TABLE X: trial')
        doc.new_page().insert_text((30,55),'Same subjects as in Table X with no changes to enrollment.')
        doc.save(src)
    def toy(name,value):return dict(page=1,rows=[dict(name=name,values={'test':value})])
    res=across(src,[toy('A',1),toy('a',3),toy('B',9)])
    check([x['columns']['test'] for x in res['same_row_candidates'][0]]==[1,3] and len(res['same_row_candidates'])==1 and any(x['page']==2 for x in res['discussion']),'cross-table rows, original values and next-page discussion')
