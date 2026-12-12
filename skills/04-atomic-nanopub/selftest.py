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
    from derive import derive
    from read_back import inspect_file
    out=work/'result.trig'
    out.write_text(run(data)['trig'],encoding='utf8')
    report=inspect_file(out)
    check(len(report['records'])==1 and not report['errors'],'four linked graphs read back')
    check('Example Author' in out.read_text(encoding='utf8'),'paper author retained separately')
    obs=[dict(data['claims'][0],id=str(i),object=n,quote='value '+n) for i,n in enumerate(['3','7','5'])]
    spec=dict(id='diff',target='last',reference='previous',order=['0','1','2'],creator='test',unit='mm',scope='same setting')
    check(derive(obs,spec)['object']=='-2 mm','adjacent row subtraction preserves sign')
    obs[-1]['quote']='value 15'
    try:derive(obs,spec)
    except ValueError:print('PASS a substring of another number is not evidence')
    else:raise AssertionError('bad numeric evidence')

    from source_version import review as check_version
    reference="arXiv:1803.12345v2"
    check(check_version(reference,{"A":"Proceedings 2020"}) and not check_version(reference,{"A":reference}),"preprint identifier compared with source version")

from source_version import review as review_preprint
pages={'paper.pdf':'arXiv:2301.01234v2'}
check(not review_preprint('https://arxiv.org/abs/2301.01234',pages),'paper-level citation accepted')
check([v['identifier'] for v in review_preprint('arXiv:2301.01234v1 and arXiv:2301.01234v2',pages)]==['2301.01234v1'],'explicit revision mismatch detected')

from locate import CAP as header_pattern, key as header_label
candidates="TABLE VII: Results\nTable IV shows the evidence.\nFig. ix. Views\n表 S2：数据\nTable is part of the appendix.\nTable IIX: bad\nFigure 2.4: Panels"
check([header_label(m) for m in header_pattern.finditer(candidates)]==['Table VII','Figure IX','Table S2','Figure 2.4'],'Roman and appendix captions separated from prose')

from derive import derive as calc_pair
points=[dict(id=k,subject=k,relation='error',object=v,location='p1',quote='score '+v,source='s',conditions={'split':'test'}) for k,v in [('old','13.25%'),('new','9.75%')]]
spec=dict(id='d',target='new',reference='old',order=['old','new'],scope='test',unit='pp',creator='test',operation='reduction',match=['split'])
check(calc_pair(points,spec)['object']=='+3.50 pp' and calc_pair(points,{**spec,'operation':'change'})['object']=='-3.50 pp','reduction preserves reference and sign')
points[0]['conditions']['split']='dev'
try:calc_pair(points,spec)
except ValueError:check(True,'unmatched experimental split blocked')
else:raise AssertionError('split changed')
