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
    import fitz
    from cells import grid, infer
    with fitz.open() as doc:
        page=doc.new_page()
        for y,a,b in [(36,'unit','value'),(58,'Alpha','3.20'),(80,'Beta','-')]:
            page.insert_text((35,y),a)
            page.insert_text((158,y),b)
        xs,ys=infer(page,('Alpha','Beta'),2)
        cells=grid(page,xs,ys)
        check([[c['text'] for c in row] for row in cells]==[['Alpha','3.20'],['Beta','-']], 'two rows retain precision and missing value')
        check(cells[0][0]['box'][2]<=cells[0][1]['box'][0], 'cell coordinates do not overlap')
        try:grid(page,[25,130,100],[20,40])
        except ValueError:print('PASS invalid boundaries rejected')
        else:raise AssertionError('invalid boundaries accepted')

from verify_cells import audit
with fitz.open() as doc:
    pg=doc.new_page(width=250,height=160)
    pg.insert_text((35,60),'C15')
    pg.insert_text((115,60),'3.20')
    records={'physical_page':1,'cells':[{'text':q[4],'bbox':list(q[:4])} for q in pg.get_text('words')]}
    check(audit(doc,records)['matched_tokens']==2,'matching identifier and numeric value located')
    records['cells'][0]['bbox']=[20,240,50,265]
    records['cells'][1]['bbox']=[30,40,70,70]
    check(set(audit(doc,records)['flags'])=={'outside_page_or_reversed','check_token_at_position'},'wrong scale and wrong column flagged')
    records['physical_page']=2
    check(audit(doc,records)['flags']=={'invalid_physical_page':2},'page outside document identified')

from locate import CAP as header_pattern, key as header_label
candidates="TABLE VII: Results\nTable IV shows the evidence.\nFig. ix. Views\n表 S2：数据\nTable is part of the appendix.\nTable IIX: bad\nFigure 2.4: Panels"
check([header_label(m) for m in header_pattern.finditer(candidates)]==['Table VII','Figure IX','Table S2','Figure 2.4'],'Roman and appendix captions separated from prose')

with fitz.open() as doc:
    pg=doc.new_page()
    for x in (30,280):
        for y,label in [(70,'R1'),(90,'R2')]:
            pg.insert_text((x,y),label)
            pg.insert_text((x+95,y),'4.20' if x==30 else '7.30')
    rect=fitz.Rect(265,50,465,115)
    xs,ys=infer(pg,['R1','R2'],2,clip=rect)
    right=grid(pg,xs,ys,rect)
    check([r[1]['text'] for r in right]==['7.30','7.30'] and right[0][0]['box'][0]>260,'local selection preserves original page coordinates')

from body_flow import ordered,render
with fitz.open() as doc:
    pg=doc.new_page()
    for x,y,t in [(320,55,'New heading'),(50,440,'Prior text'),(320,340,'Second segment')]:pg.insert_text((x,y),t)
    clips=[(30,320,240,600),(280,20,520,160),(280,270,520,430)]
    body=render(ordered(pg,clips))
    check(body.index('Prior text')<body.index('New heading')<body.index('Second segment'),'uneven columns follow explicit reading sequence')
    try:ordered(pg,[clips[0],clips[0]])
    except ValueError:check(True,'overlapping line rejected')
    else:raise AssertionError('duplicated line')

from order_audit import inspect_page
with fitz.open() as doc:
    pg=doc.new_page()
    a='continued from the last page to the lower left. The final paragraph ends here.'
    b='IV. RESEARCH METHODS'
    c='Two further observations follow the first study. Both use the same treatment.'
    pg.insert_textbox(fitz.Rect(40,360,260,600),a)
    pg.insert_textbox(fitz.Rect(330,78,557,104),b)
    pg.insert_textbox(fitz.Rect(330,123,557,304),c)
    check(not inspect_page(pg,a+b+c)['read_again'],'continuation before new section accepted')
    check(inspect_page(pg,c+a)['missing_titles']==[b] and len(inspect_page(pg,c+a)['read_again'])==2,'omitted heading and early right column detected')
