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
    f=work/'source.json'
    f.write_text('{"run":[{"batch":8}]}',encoding='utf8')
    cfg=work/'final.json'
    cfg.write_text('{"trial":{"batch":16}}',encoding='utf8')
    record={'run':'trial','field':'batch','json_file':str(f),'pointer':'/run/0/batch','value':16}
    x=run(dict(observations=[record],final_config=str(cfg)))
    check(x['matrix'][0]['evidence'][0]['value']==8,'actual value read from run file')
    check(len(x['review'])==2,'both incorrect transcription and final config detected')
    cfg.write_text('{"trial":{"batch":8}}',encoding='utf8')
    record['value']=8
    check(not run(dict(observations=[record],final_config=str(cfg)))['review'],'consistent settings pass')

    from linear_check import calculate
    line=calculate("0.3","-1.4","10","4.6")
    check(not line["matches_at_reported_precision"] and line["y_at_reported_zero"]=="-0.02","rounded input discrepancy exposed")
    check(line['ratio_y_over_x']=='0.16' and line['change_per_x']=='0.3','slope distinguished from total ratio')

    from compare_replay import compare
    check(list(compare({"a":1},{"a":True}))[0][0]=="/a" and list(compare({"a":[]},{"a":[],"b":3}))[0][0]=="/b","replay field and type differences detected")

    from editor_check import review as editorial
    sentence="记录准确率和错误率的配对差，比较增益方向。"
    check(editorial(sentence) and not editorial(sentence+"准确率用新减旧，错误率用旧减新，正值为改善。"),"opposing metric directions need a sign convention")

from conditions import decide, probes
limits=[dict(field='temperature',op='>',limit=10,step=0.1,equality_unknown=True),
        dict(field='time',op='<=',limit=30,step=1)]
check([v['expected']['applicable'] for v in probes({'temperature':20,'time':10},limits)]==[False,None,True,True,True,False],'each limit tested below, at and above its boundary')
check(decide({'time':10},limits)['unresolved']==['temperature'],'missing independent condition left unknown')
check(decide({'temperature':9,'time':32},limits)['outside']==['temperature','time'],'all failing conditions retained')

from locate import CAP as header_pattern, key as header_label
candidates="TABLE VII: Results\nTable IV shows the evidence.\nFig. ix. Views\n表 S2：数据\nTable is part of the appendix.\nTable IIX: bad\nFigure 2.4: Panels"
check([header_label(m) for m in header_pattern.finditer(candidates)]==['Table VII','Figure IX','Table S2','Figure 2.4'],'Roman and appendix captions separated from prose')

from conditions import assessed
failed=assessed({'temperature':18,'time':40},limits,2.3)
check('time' in failed['reason'] and 'temperature' not in failed['reason'] and failed['reported'] is None,'second condition supplies actual reason')
doubled=assessed({'temperature':9,'time':31},limits,0)
check(all(k in doubled['reason'] for k in ['temperature','time']) and doubled['raw']==0,'all relevant exceptions explained')
unresolved=assessed({'temperature':10,'time':30},limits,0)
check(unresolved['applicable'] is None and '需确认' in unresolved['reason'],'ambiguous equality flagged')
check(assessed({'temperature':11,'time':30},limits,0)['reported']==0,'zero estimate kept when in range')

from rule_replay import audit
rule_versions={'prev':dict(rules=[dict(field='z',op='>=',limit=1)],log_count=3),'now':dict(rules=[dict(field='z',op='>',limit=1)])}
snapshot=[dict(id='q',z=1),dict(id='r',z=0)]
v=audit(snapshot,rule_versions)
check(v['prev']['count_difference']==-2 and v['prev']['ids_accepted']==['q'] and v['now']['ids_accepted']==[],'same records under inclusive and exclusive rules, independent of historical counts')
check(audit(snapshot+[dict(id='unknown')],rule_versions)['prev']['count_difference'] is None,'unresolved historical comparison')

from reporting import report
def derived(row,settings):return row['x']*settings['factor']
cfg={'settings':{'factor':1,'digits':2},'records':[{'id':'z','n':7,'x':3.125}],'rules':[{'field':'n','op':'>','limit':7}]}
older=report(cfg,derived)['results'][0]
cfg['rules'][0]['op']='>='
newer=report(cfg,derived)['results'][0]
check(older['raw_score']==newer['raw_score']==newer['reported_score']==3.13 and older['reported_score'] is None and older['reason']!=newer['reason'],'changing the operator in configuration changes eligibility and reason but not the score')
