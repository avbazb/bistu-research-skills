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
    from build_audit import diagnostics
    check(run(data)['first_error']['kind']=='error','fatal error located')
    warnings=diagnostics("LaTeX Warning: Reference x on page 1 undefined on input line 3.\nMissing character: There is no X",'',0)
    check([x['kind'] for x in warnings]==['reference','glyph'],'unresolved reference and missing glyph found')
    f=work/'main.tex'
    f.write_text(r'\documentclass{article}\begin{document}Coverage 91% in the sample.\end{document}',encoding='utf8')
    from tool import check_tex_source
    check(any(x['kind']=='percent_comment' for x in check_tex_source(f)),'unescaped percentage flagged')
    f.write_text(f.read_text().replace('%',r'\%'),encoding='utf8')
    check(not check_tex_source(f),'escaped percentage accepted')

    from table_math import rows
    grid=rows(r"\begin{tabular}{lrr} Name & X & Y \\ Base & 5.2 & -- \\ Other & 4.1 & 2.0 \\ \end{tabular}")[0]
    check(grid['parsed_rows']==2 and grid['differences'][0]['target_minus_reference']==['-1.1',None],'table header excluded and missing value retained')

    table=r"\begin{tabular}{lccc} Item & \multicolumn{2}{c}{Score} & \\ A & 1 & 3 & 5 \\ \end{tabular}"
    check(rows(table)[0]['header_review'] and not rows(table.replace('{2}{c}{Score} &','{3}{c}{Score}'))[0]['header_review'],'unassigned grouped heading reviewed')

    from crosspage import review as page_review
    src={'sample.pdf':{'Table 12':[{'page':4}]}}
    check(page_review('Table~12, physical page~9.',src) and not page_review('Table~12, physical page~4.',src),'wrong physical page detected')

    from source_rows import differences
    pair=[{'y':55,'values':['1.4','2.2']},{'y':66,'values':['1.4','2.2']}]
    count,missing=differences(pair,r"A & 1.4 & 2.2 \\")
    check(count==1 and missing[0]['y']==66,'identical data rows counted separately')

    from table_math import enumerate_counts
    phrase="The three differences are A: 1.3 and B: -2.0."
    check(enumerate_counts(phrase) and not enumerate_counts(phrase.replace("three","two")),"prose count checked against numeric list")

    from check_output_contract import stale_build
    import hashlib
    f=work/"main.tex"
    f.write_text("first",encoding="utf8")
    (work/"main.pdf.receipt.json").write_text(json.dumps(dict(entry_sha256=hashlib.sha256(f.read_bytes()).hexdigest())),encoding="utf8")
    check(not stale_build(work),"matching source and build receipt")
    f.write_text("second",encoding="utf8")
    check(stale_build(work),"source edit after build detected")

    from restore_source import recover
    src=work/"builds"/"first"
    src.mkdir(parents=True)
    (src/"paper.tex").write_text("version 1",encoding="utf8")
    d=hashlib.sha256((src/"paper.tex").read_bytes()).hexdigest()
    pdf=work/"paper.pdf"
    pdf.write_bytes(b"example fixture")
    proof={"pdf_sha256":hashlib.sha256(pdf.read_bytes()).hexdigest(),"entry_sha256":d,"build":{"source_files":{"paper.tex":d}}}
    (work/"paper.pdf.receipt.json").write_text(json.dumps(proof),encoding="utf8")
    recover(pdf,work/"builds",work/"copy")
    check((work/"copy/paper.tex").read_text(encoding="utf8")=="version 1","matching source snapshot recovered")
    pdf.write_bytes(b"different")
    try:recover(pdf,work/"builds",work/"invalid")
    except ValueError:print("PASS different PDF rejected")
    else:raise AssertionError("unexpected recovery")

    from source_version import review as check_version
    reference="arXiv:1803.12345v2"
    check(check_version(reference,{"A":"Proceedings 2020"}) and not check_version(reference,{"A":reference}),"preprint identifier compared with source version")

    f=work/'heading.tex'
    f.write_text(r'\section{References}\label{sec:ref}\begin{thebibliography}{1}',encoding='utf8')
    check(any(x['kind']=='duplicate_bibliography_heading' for x in check_tex_source(f)),'repeated bibliography heading flagged')
    f.write_text(r'\section{References}\printbibliography[heading=none]',encoding='utf8')
    check(not check_tex_source(f),'suppressed automatic heading allowed')

from source_version import review as review_preprint
pages={'paper.pdf':'arXiv:2301.01234v2'}
check(not review_preprint('https://arxiv.org/abs/2301.01234',pages),'paper-level citation accepted')
check([v['identifier'] for v in review_preprint('arXiv:2301.01234v1 and arXiv:2301.01234v2',pages)]==['2301.01234v1'],'explicit revision mismatch detected')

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

from bundle import publish
with TemporaryDirectory() as temp:
    base=Path(temp)
    final=base/'project'
    for k in range(3):
        incoming=base/str(k)/'fresh'
        incoming.mkdir(parents=True)
        record=base/f'log-{k}';record.mkdir()
        (incoming/'a.tex').write_text(str(k),encoding='utf8')
        if k<2:publish(incoming,final,record)
        if k==1:
            check((final/'a.tex').read_text()=='1' and (record/'previous/a.tex').read_text()=='0','validated project replaced as a unit and previous contents saved')
            (final/'a.tex').write_text('manual',encoding='utf8')
        if k==2:
            try:publish(incoming,final,record)
            except ValueError:check((final/'a.tex').read_text()=='manual','edits in delivered project preserved')
            else:raise AssertionError('overwrote manual edit')

from summary_rows import summaries
def sample(label,a,b):return dict(name=label,values={'A':a,'B':b})
checks=list(summaries([sample('q','3','4'),sample('p','5','2'),sample('k','1','7'),sample('range','2','2')],['A','B']))[0]['arithmetic_checks']
check(checks[0]['unmatched']==['A','B'] and [x['omitted'] for x in checks[1:]]==['k'] and checks[1]['n']==2,'all-column summary calculation and tested exclusions')

from bundle import attach_transcript
from check_output_contract import stale_build
import hashlib
with TemporaryDirectory() as temp:
    base=Path(temp)
    final=base/'delivery'
    for version in ['a','b']:
        staging=base/version/'draft'
        staging.mkdir(parents=True)
        record=base/('logs'+version)
        record.mkdir()
        (record/'build-transcript.txt').write_text('compiler '+version)
        (staging/'main.pdf').write_bytes(version.encode())
        (staging/'main.pdf.receipt.json').write_text(json.dumps({'pdf_sha256':hashlib.sha256(version.encode()).hexdigest()}))
        attach_transcript(staging,record)
        publish(staging,final,record)
    check((final/'build-transcript.txt').read_text()=='compiler b' and (record/'previous/build-transcript.txt').read_text()=='compiler a' and not stale_build(final),'rebuild updates the managed transcript together with the PDF')
    (final/'main.pdf').write_bytes(b'c')
    check(len(stale_build(final))==1,'changed PDF detected despite a valid source')

with TemporaryDirectory() as temp:
    base=Path(temp)
    dest=base/'project';dest.mkdir()
    stage=base/'work/valid';stage.mkdir(parents=True)
    record=base/'logs';record.mkdir()
    (stage/'main.tex').write_text('a')
    publish(stage,dest,record)
    check((dest/'main.tex').read_text()=='a','pre-created empty project directory accepted')

from byline import matches
sample_text='Study of Data\nJane Example\nCollege'
check(matches(r'\title{A new note}\author{Jane Example}',sample_text)==['Jane Example'],'attribution for a differently titled summary')
check(not matches(r'\title{Study of Data}\author{Jane Example}',sample_text) and not matches(r'\title{A note}\author{}',sample_text),'same title or blank byline accepted')

from cite_check import mismatch
front='Life in a River at Night\nAn Example'
ref=r'\bibitem{study} An Example, “Life in a River at Night.”'
check(not mismatch(ref,front) and mismatch(ref,'Annual counts of seasonal coastal birds. Another Author'),'single quoted work title checked against the first page')
check(not mismatch(ref+ref,'Annual counts of seasonal coastal birds. Another Author'),'multiple works require their own source mapping')

with TemporaryDirectory() as tmp:
    folder=Path(tmp);final=folder/'project'
    for version in ['initial','rebuilt']:
        draft=folder/version/'draft'
        draft.mkdir(parents=True)
        logs=folder/version/'logs';logs.mkdir()
        (draft/'main.tex').write_text(version)
        publish(draft,final,logs,version=='rebuilt')
        if version=='initial':(final/'main.tex').write_text('hand-edited')
    check((logs/'previous/main.tex').read_text()=='hand-edited' and (final/'main.tex').read_text()=='rebuilt','explicit recovery archives prior manual changes')

from article import manuscript
from brief import compact,balance_columns
example=json.loads((here/'linked.json').read_bytes())
text=compact(manuscript(example))
check(text.count('4.25')==1 and text.count(r'\StudyValue{1.2.2}')==2,'single value drives prose and table')
check(r'\StudyChange{1.1.2}{1.2.2}' in text,'signed change calculated by the editable TeX source')
check(balance_columns(text)==text,'balancing is idempotent')
example['paragraphs']=['[[cell:1.8.1]]']
try: manuscript(example)
except ValueError:check(True,'missing cells point back to the address')
else:raise AssertionError('missing cell')

example=json.loads((here/'linked.json').read_bytes())
example.update(readings={'day':'[[delta:1.1.2,1.2.2]]'},paragraphs=['[[use:day]] points.','Again [[use:day]] points.'],notes='Revised minus original: [[use:day]].')
copy=manuscript(example)
check(copy.count(r'\StudyChange{1.1.2}{1.2.2}')==3 and '[[use:' not in copy,'one named delta feeds repeated statements and table notes')
example['notes']='[[use:night]]'
try: manuscript(example)
except ValueError as exc:check('night' in str(exc),'missing named reading identifies the unknown reference')
else:raise AssertionError('unknown named value')

v=json.loads((here/'linked.json').read_bytes())
v.update(readings={'a':'[[delta:1.1.2,1.2.2]]','b':'[[delta:1.1.3,1.2.3]]'},paragraphs=['From [[pair:a]] and from [[pair:b]]. [[rank:lower|a|b]]'])
val=manuscript(v)
check(val.count(r'\StudyChange{1.')==2 and '[[pair:' not in val and '[[rank:' not in val,'each pair inserts two readings and a single signed difference')
check('sign(' in val and 'changes are equal' in val,'the source contains a live three-way comparison with a tie')

e=json.loads((here/'pair-example.json').read_bytes())
v=manuscript(e)
check('[[direction:' not in v and ' lower' in v and ' higher' in v and 'unchanged' in v,'direction and magnitude share the named pair including a tie')
e['paragraphs']=['[[direction:absent]]']
try: manuscript(e)
except ValueError as err:check('absent' in str(err),'recover a missing difference by name')
else:raise AssertionError('missing named difference')
