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
    claim=data['claims'][0]
    f=work/'intro.md'
    data['manuscript']=str(f)
    f.write_text(claim['text'],encoding='utf8')
    claim['support'][0]['marker']='[D1]'
    check(not run(data)['review'],'manuscript and evidence agree')
    f.write_text('A new sentence.',encoding='utf8')
    check(any('no longer' in str(x) for x in run(data)['review']),'stale source map detected')
    claim['kind']='comparison'
    claim['support'][0].update(conditions={'split':'training'},arms=['A','B'])
    claim['support'].append(dict(claim['support'][0],conditions={'split':'test'}))
    check(any('split' in x for x in run(data)['review']),'training and test conditions distinguished')

    from compose import compose
    item=json.loads((here / "example.json").read_bytes())
    item['result']={'answer':'A measurement.'}
    case={'case_id':'example','output_contract':['case_id','answer','artifacts','evidence']}
    state=compose(item,work,case)
    mapping=json.loads((work/'sources.json').read_bytes())
    check(state['result_written'] and mapping['claims'][0]['text']==f.read_text(encoding='utf8').strip(),'publication and source map use one sentence')
    item['claims'][0]['support'][0]['marker']='[wrong]'
    try:
        compose(item,work,case)
    except ValueError as e:
        check('marker' in str(e),'missing marker rejected before writing')
    else:
        raise AssertionError('accepted an absent marker')

    from compose import wording
    entry={"id":"x","kind":"comparison","text":"误差由 8.8% 降至 6.2%。","support":[{"id":"D","quote":"8.8 (Lee et al., 2020)"}]}
    check(bool(wording([entry])),'third-party attribution needs review')

    from editor_check import listed
    f.write_text("The final revision.",encoding="utf8")
    check("sources.json" in listed(work,{"intro.md","sources.json"}),"stale mapping flagged in delivered files")

    entry["support"]=[{"id":"source","quote":"set A","conditions":{"width":12}},{"id":"source","quote":"set B","conditions":{"width":20}}]
    check(any(x.get("condition")=="width" for x in wording([entry])),"other variables changed across the two arms")

    from source_version import review as check_version
    reference="arXiv:1803.12345v2"
    check(check_version(reference,{"A":"Proceedings 2020"}) and not check_version(reference,{"A":reference}),"preprint identifier compared with source version")

    from editor_check import review as editorial
    sentence="记录准确率和错误率的配对差，比较增益方向。"
    check(editorial(sentence) and not editorial(sentence+"准确率用新减旧，错误率用旧减新，正值为改善。"),"opposing metric directions need a sign convention")

from source_version import review as review_preprint
pages={'paper.pdf':'arXiv:2301.01234v2'}
check(not review_preprint('https://arxiv.org/abs/2301.01234',pages),'paper-level citation accepted')
check([v['identifier'] for v in review_preprint('arXiv:2301.01234v1 and arXiv:2301.01234v2',pages)]==['2301.01234v1'],'explicit revision mismatch detected')

from pair_rows import pairs,rows
sample=[]
for y,label in [(30,'Control'),(42,'Treatment')]:
    for x,token in [(10,label),(120,'15.0'),(155,'18.6')]:
        sample.append((x,y,x+16,y+8,token))
lines=list(rows(sample))
check(len(list(pairs(lines)))==1,'adjacent numeric columns suggested for review')
lines[1]['x'][1]+=30
check(not list(pairs(lines)),'nonaligned columns rejected')
text='两组同时改变网络和输入，研究拟判断组件收益是否跨任务一致。'
check({'check_comparator','define_consistency'}<={r['text'] for r in editorial(text)},'confounding and missing decision rule highlighted')
check(not editorial('同一配置中增加组件后，逐任务计算分数变化。若各任务增益均为正，则方向一致。'),'explicit decision rule accepted')

from editor_check import review as inspect_citation
check(any(x['text']=='author_year' for x in inspect_citation('张等人的研究讨论了两组读数。')),'missing year flagged')
check(not inspect_citation('张等（2021）对同批次样本比较了两组读数。'),'author and year retained')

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
grid=[]
for y,line in [(10,['sensors','trials','MAE','RMSE']),(22,['3','7','1.03','2.01']),(34,['7','3','1.08','2.06'])]:
    for n,label in enumerate(line):
        grid.append((40*n,y,40*n+12,y+6,label))
shown=find_tables(grid)[0]['rows']
check(shown[0]['parameters']['trials']['value']=='7' and shown[1]['parameters']['sensors']['value']=='7' and shown[1]['values']['MAE']=='1.08','identical numeric labels in separate columns retain their settings')
mixed=grid+[(x,y,x+10,y+6,label)for y,label in ((10,'other'),(22,'A'),(34,'B'))for x in (66,)]
check(all(not r['parameters'] for t in find_tables(mixed) for r in t['rows']),'do not read parameters from the neighbouring table past a row label')
tokens=[q for q in tokens if q[4]!='6.30']
check(not any('in-out' in t['columns'] for t in find_tables(tokens)),'incomplete numeric row not silently shifted')

from editor_check import review as review_keys
check(any(h['text']=='source_key' for h in review_keys('Chen（2011）的研究[A]说明了这一点。')),'mixed working key and author-year citation found')
check(not review_keys('Chen（2011）报告了结果。'),'author-year citation without extra key accepted')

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

from align_variants import trailing, families
def trial(label,y,size='1.0'):
    return [(x,y,x+8,y+8,t) for x,t in zip((0,80,92,120,135),[label,size,'M','3.0','1.0'])]
block=trial('Q (control)',1)+trial('Q + S',12)+trial('P',23)
check(len(families(trailing(block+trial('P + S',34))))==1,'shared change on two separate objects')
check(not families(trailing(block+trial('P + S',34,'7.0'))),'mismatched parameter size cannot complete paired comparison')

from intersect import cross
group=[[dict(page=2,grid=1,row='a',columns={'early':'4.30','late':'4.10'}),dict(page=4,grid=2,row='a',columns={'summer':'4.17','winter':'5.32'})]]
caps=[dict(page=2,tag='A',caption='Response in summer.'),dict(page=4,tag='B',caption='Responses measured late.')]
check(cross(group,caps)[0]['second_minus_first']=='0.07','crossed captions identify the same season and measurement period')
caps[0]['caption']='Response in summer and winter.'
check(not cross(group,caps),'ambiguous fixed condition left unpaired')

with TemporaryDirectory() as temp:
    out=Path(temp)/'paired'
    command('compose.py',here/'contrast.json',out)
    s=(out/'intro.md').read_text('utf8')
    obs=json.loads((out/'sources.json').read_bytes())['claims'][0]['comparisons']
    check('采用甲方案时的82.0%升至采用乙方案时的83.6%' in s and obs[0]['gain']=='1.6','both ends are named in the text')
    check('上升1.6个百分点' in s and '下降0.3分' in s and obs[1]['gain']=='-0.3','accuracy and F1 use distinct units')
    from contrast import paired_claim,design
    obs=paired_claim({'contrast':{'citation':'测试','arms':['原方案','新方案'],'outcomes':[['错误率','%','5.00','4.12','lower']]}})
    check(obs['comparisons'][0]['target_minus_reference']=='-0.88' and obs['comparisons'][0]['gain']=='0.88','signed change and benefit distinguished')
    planned=design({'design':{'fixed':'训练集','arms':['原方案','新方案'],'repeat':'种子','metrics':[['错误率','lower','%']],'decision':'逐项报告'}})
    check('原方案的值减去新方案的值' in planned['text'],'order of subtraction matches improvement direction')
    spec={'fixed':'设备与环境','arms':['方案甲','方案乙'],'group':'实验室','repeat':'样本','count':7,'metrics':[['偏差绝对值','lower','mm']],'criterion':'all_positive'}
    each=design({'design':spec})['text']
    mean=design({'design':dict(spec,criterion='positive_means')})['text']
    check('相同的7个样本' in each and '组合只运行两次' in each and '每个样本的各项差值都大于零' in each,'pair assignment and strict improvement apply to every observation')
    check('各项均值都大于零' in mean and '各项均值' not in each,'per-group means have a distinct decision rule')

    sentences=json.loads((out/'sources.json').read_bytes())['sentences']
    check(len(sentences)>2 and all(s[v['start']:v['end']]==v['text'] for v in sentences),'sentence locations agree with exported manuscript')

    from paragraphs import connect
    for key in ('one','two'):
        (out/(key+'.json')).write_text(json.dumps({'authors':[key],'paragraphs':{'p7':'Finding from '+key}}),encoding='utf8')
    refs=connect({'claims':[{'support':['one@p7','two@p7']}]},out)['claims'][0]['support']
    check([v['article']['authors'][0] for v in refs]==['one','two'] and refs[1]['quote']=='Finding from two','shared paragraph numbers retain distinct authors and text')
    (out/'draft.md').write_text('@question 指标如何变化？\none.json@p7 甲报告了第一项观察。\ntwo.json@p7 乙报告了另一项观察。\n@gap:one.json@p7+two.json@p7 比较条件尚未统一。\n\n@test 设备|批次|样本|甲|乙|误差,lower,mm|all_positive\n@answer 已写出方案。','utf8')
    command('compose.py',out/'draft.md',out/'article')
    rows=json.loads((out/'article/sources.json').read_bytes())['sentences']
    check([r['quote'] for r in rows[3]['support']]==['Finding from one','Finding from two'],'manuscript joins original passages across documents')
    check('大于零' in rows[-1]['text'] and rows[-1]['kind']=='plan','plan text and decision stay separate from prior findings')

from contrast import paired_claim
item = dict(contrast=dict(citation="甲（2021）",arms=["甲组","乙组"],outcomes=[["困惑度","子词",6,4,"lower"]],additional_results=["丙组为3。","丁组为2。"]))
body=paired_claim(item)["text"]
check(body.endswith("丙组为3。丁组为2。") and "子词" not in body,"retain multiple additional results and leave perplexity dimensionless")
item["contrast"].update(additional_results="丙组为3。",outcomes=[["时延","秒",4,2,"lower"]])
body=paired_claim(item)["text"]
check(body.endswith("丙组为3。") and "下降2秒" in body,"retain single additional result and physical units")

spec=dict(fixed='固定仪器',group='每组试件',repeat='至少5个预先公布的随机种子',arms=['甲','乙'],metrics=[['误差','lower','mm']],decision='乙减甲的误差差值逐次均小于0才称为降低。')
statement=design({'design':spec})['text']
check('正值表示' not in statement and '甲的值减去乙' not in statement and '乙减甲' in statement,'a supplied signed decision keeps its own subtraction order')
check('固定固定' not in statement and '至少5个' in statement and '各每' not in statement,'preserve repetition count without duplicated modifiers')

from manuscript import selected_rows
pairs={k:dict(row=k,settings={'x':dict(value=v),'y':dict(value=w)}) for k,v,w in [('a','1','4'),('b','4','2'),('c','2','4'),('d','2','8')]}
check([k for k,v in selected_rows(pairs,['x=2,1','y=4'])]==['c','a'],'select the exact parameter column and preserve requested order across several conditions')
from compose import compose
with TemporaryDirectory() as d:
    source=dict(sources=[],claims=[dict(id='new',kind='plan',text='拟用独立样本开展复验。',support=[])])
    compose(source,Path(d),None)
    result=json.loads((Path(d)/'sources.json').read_bytes())
    check(result['sources'][0]['origin']=='manuscript','mark new proposals as manuscript material rather than published evidence')

from table_focus import summaries
rows={'p2t1r'+str(i):dict(row=name,settings={'dose':{'value':value}},metrics={'left':{'value':x},'right':{'value':y}})for i,(name,value,x,y)in enumerate([('A','7','2','7'),('B','1','1','8'),('Δ','3','1','-1')],1)}
outcome='\\n'.join(summaries(rows,'浓度1、3、7的实验'))
check(outcome.index('dose=1')<outcome.index('dose=3')<outcome.index('dose=7'),'report task levels in question order')
check('A 减 B' in outcome,'recover subtraction order from all printed cells')
rows['p2t1r3']['metrics']['right']['value']='1'
check(not any('逐列复算' in line for line in summaries(rows,'')),'omit sign inference when columns disagree')

from manuscript import labelled_lines
check(labelled_lines('A.pdf@p1b4 已报道。B.pdf@p2t1r1+B.pdf@p2b7 独立结果。@plan 拟重复。@answer 完成。')==['A.pdf@p1b4 已报道。','B.pdf@p2t1r1+B.pdf@p2b7 独立结果。','@plan 拟重复。','@answer 完成。'],'recover inline source and plan boundaries')
check(labelled_lines('A.pdf@p1b4 Result: 0.21. Contact a@localhost.\n\n@plan 再测。')==['A.pdf@p1b4 Result: 0.21. Contact a@localhost.','','@plan 再测。'],'keep decimal points, email and paragraph boundaries')
