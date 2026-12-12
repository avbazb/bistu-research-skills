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
    data['queries']=[dict(id='q',text='误差')]
    inp=work/'input.json'
    inp.write_text(json.dumps(data),encoding='utf8')
    command('notebook.py',inp,work/'book')
    command(work/'book/query.py','--check')
    check(json.loads((work/'book/answers.json').read_bytes())['q'][0]['id']=='n1','portable search')
    (work/'book/answers.json').write_text('{}',encoding='utf8')
    command(work/'book/query.py','--check',success=False)
    command(work/'book/query.py','--write')
    command(work/'book/query.py','--check')
    check(True,'stale answer detected and regenerated')
    data['notes'][0]['claim']='A 的平均误差为 3.5 mm'
    check(any('absent' in str(x) for x in run(data)['review']),'unsupported decimal flagged')

from locate import CAP as header_pattern, key as header_label
candidates="TABLE VII: Results\nTable IV shows the evidence.\nFig. ix. Views\n表 S2：数据\nTable is part of the appendix.\nTable IIX: bad\nFigure 2.4: Panels"
check([header_label(m) for m in header_pattern.finditer(candidates)]==['Table VII','Figure IX','Table S2','Figure 2.4'],'Roman and appendix captions separated from prose')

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
