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
    data['old_numbers']={'6':'a','7':'b','8':'c'}
    data['refs'].append(dict(data['refs'][1],id='c'))
    data['merges']=[{'from':'c','into':'b','reason':'identical test record'}]
    data['text']='正文[8]，题注[6–8]，附录[7]。'
    result=run(data)
    check(result['text']=='正文[1]，题注[1, 2]，附录[1]。','renumber after merge across sections')
    check(len(result['numbered_refs'])==2 and len(result['occurrences'])==3,'bibliography matches all occurrences')
    data['text']='正文[9]'
    try:run(data)
    except ValueError:print('PASS unknown source rejected')
    else:raise AssertionError('unknown citation accepted')

    from source_version import review as check_version
    reference="arXiv:1803.12345v2"
    check(check_version(reference,{"A":"Proceedings 2020"}) and not check_version(reference,{"A":reference}),"preprint identifier compared with source version")

from source_version import review as review_preprint
pages={'paper.pdf':'arXiv:2301.01234v2'}
check(not review_preprint('https://arxiv.org/abs/2301.01234',pages),'paper-level citation accepted')
check([v['identifier'] for v in review_preprint('arXiv:2301.01234v1 and arXiv:2301.01234v2',pages)]==['2301.01234v1'],'explicit revision mismatch detected')

from linear_check import calculate
line=calculate('0.5','-2','10','4.1')
check(line['zero_of_displayed_line']=='4' and not line['matches_at_reported_precision'],'printed intercept checked independently')
check(line['y']=='3.0' and line['ratio_y_over_x']=='0.3','slope kept separate from ratio')

from identity import identities
links=identities('旧文献 [3] doi:10.5500/Test-X；[8] https://doi.org/10.1122/xyz.',{'A':'10.1122/XYZ','B':'10.5500/test-x'})
check([(v['original_number'],v['first_page_hits']) for v in links]==[('3',['B']),('8',['A'])],'old DOI assignments preserved despite order')
check(identities('句中错引[2]。另见[7]。',{'a':'10.1122/xyz'})==[],'ordinary citations do not define identities')

from locate import CAP as header_pattern, key as header_label
candidates="TABLE VII: Results\nTable IV shows the evidence.\nFig. ix. Views\n表 S2：数据\nTable is part of the appendix.\nTable IIX: bad\nFigure 2.4: Panels"
check([header_label(m) for m in header_pattern.finditer(candidates)]==['Table VII','Figure IX','Table S2','Figure 2.4'],'Roman and appendix captions separated from prose')

from identity import check as compare_ids
with TemporaryDirectory() as d:
    base=Path(d);(base/'task.md').write_text('verify',encoding='utf8')
    title='Measure flow in porous media'
    (base/'refs.json').write_text(json.dumps([dict(title=title,doi='10.9999/record-x')]),encoding='utf8')
    check(len(compare_ids(base,{'p':title+' 10.9999/record-y'}))==1 and not compare_ids(base,{'p':title+' 10.9999/record-x'}),'catalog and title page discrepancy preserved')
