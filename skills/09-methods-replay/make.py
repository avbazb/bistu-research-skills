"""Emit a standalone reproducible package from formula, raw measurements, and reporting policy."""
from pathlib import Path
import sys,subprocess,json
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def body(p,before):return (Path(__file__).parent/p).read_text('utf8').split(before)[0]
def publish(out,request,rows):
    """Write the supplied contract and link it to the results of this computation."""
    if not request:return
    case=read(Path(request['case']))
    values=request.get('result',{})
    files=['methods.md','config.json','replay.py','deltas.json']
    if 'pairs' in rows:files.append('pairs.csv')
    records=rows['results']
    accepted=[str(x['id']) for x in records if x['eligible'] is True]
    summary=f'已计算 {len(records)} 条，纳入 {len(accepted)} 条。'
    if accepted and len(accepted)<=12:summary+=' 纳入编号为 '+ '、'.join(accepted)+'。'
    fields=dict(case_id=case['case_id'],status='partial',answer=summary,artifacts=files,
                evidence=[],changes=['从配置计算逐行分数，保留全部纳入条件和各条记录的判断。'],uncertainty=[])
    fields.update(values)
    fields['case_id']=case['case_id']
    c=case['output_contract']
    if isinstance(c,dict):
        needed=c.get('required',list(c.get('properties',c)))
    else:needed=c
    if any(k not in fields for k in needed):
        print('Write task-specific fields in result:',[k for k in needed if k not in fields])
    (out/'result.json').write_text(json.dumps(fields,ensure_ascii=False,indent=2)+'\n','utf8')

def report_table(result):
    for r in result['results'][:16]:
        print(r['id'],r.get('derived',{}),'unfiltered',r['raw_score'],'reported',r['reported_score'],r['reason'])
    for variant in result['variants']:
        print(variant['id'],'changes',[(x['id'],x['old'],x['new']) for x in variant['differences'] if x['old']!=x['new']][:18])

def main(job,out):
    d=read(job);out.mkdir(exist_ok=True,parents=True)
    delivery=d.pop('delivery',None)
    if delivery:delivery['case']=job.parent/delivery['case']
    if 'records_file' in d:
        source=job.parent/d.pop('records_file')
        d['input_name']=source.name
        if source.suffix.lower()=='.csv':
            import csv
            with source.open('r',encoding='utf-8-sig',newline='') as fd:d['records']=list(csv.DictReader(fd))
        else:d['records']=read(source)
    if 'paired' in d:
        import matched,shutil
        d.setdefault('settings',{}).setdefault('digits',2)
        (out/'config.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
        shutil.copyfile(Path(__file__).with_name('matched.py'),out/'replay.py')
        subprocess.run([sys.executable,'-B',out/'replay.py'],check=True)
        result=read(out/'deltas.json')
        matched.write_methods(d,result,out)
        publish(out,delivery,result)
        print(result['summary'])
        return
    d.setdefault('rules',[])
    d.setdefault('settings',{}).setdefault('digits',2)
    s=body('conditions.py','def probes')+'\n'+body('reporting.py','def save_report').replace('from conditions import assessed','')+'\n'+body('formula.py','## end')
    s=s.replace("if not rules:raise ValueError('supply at least one documented condition')","if not rules:return dict(applicable=True,outside=[],unresolved=[]),[]")
    (out/'config.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
    (out/'replay.py').write_text(s,'utf8')
    subprocess.run([sys.executable,'-B',out/'replay.py'],check=True)
    result=read(out/'deltas.json')
    def fmt(x):return '—' if x is None else format(x,'.'+str(d['settings']['digits'])+'f')
    md=['# 计算方法与结果','','## 计算方法','',d.get('source',''),d.get('method','')]
    if d.get('field_labels'):
        md+=['','各字段含义见下表。','','| 字段 | 含义与单位 |','|---|---|']
        for field,meaning in d['field_labels'].items():md.append(f'| {field} | {meaning} |')
    for name,expr in list(d.get('definitions',{}).items())+[('score',d['formula'])]:
        md+=['','    '+name+' = '+expr]
    if d.get('records'):
        example=d['records'][0]
        calculated=result['results'][0]
        def readable(v):
            if isinstance(v,float):return format(v,'.10g')
            if isinstance(v,list):return '['+', '.join(map(readable,v))+']'
            return str(v).replace('|',r'\|').replace('\n',' ')
        terms=[k+' = '+readable(v) for k,v in example.items() if k!='id']
        operations=[k+' = '+readable(v) for k,v in calculated['derived'].items()]
        if terms and operations:
            md+=['','以记录 '+str(example['id'])+' 为例，输入为 '+'，'.join(terms)+'。计算得到 '+'，'.join(operations)+'。']
    md+=['',d.get('boundary',''),'','## 纳入条件','',d.get('protocol','')]
    rules=['{field} {op} {limit}'.format(**r) for r in d['rules']]
    if rules:md+=['同时满足以下条件才纳入报告。'+' 且 '.join(rules)+'。']
    digits=str(d['settings']['digits'])
    md+=['各条记录先按同一公式计算得分，最后按四舍五入保留 '+digits+' 位小数。筛选只决定该分数是否列入报告。未纳入的报告值显示为“—”。','']
    columns=list(dict.fromkeys(r['field'] for r in d['rules']))
    title=['编号',*columns,'筛选前得分','纳入','报告值','原因']
    md+=['| '+' | '.join(title)+' |','|'+'|'.join(['---']*len(title))+'|']
    for raw,v in zip(d['records'],result['results']):
        md.append('| '+' | '.join([str(v['id']),*[readable(raw.get(k,'缺记录')) for k in columns],fmt(v['raw_score']),{True:'是',False:'否',None:'待定'}[v['eligible']],fmt(v['reported_score']),v['reason']])+' |')
    for alt in result['variants']:
        md+=['','## 方案 '+str(alt['id']),'']
        for row in alt['differences']:
            md.append('- '+str(row['id'])+' 的报告值由 '+str(row['old'] if row['old'] is not None else '未纳入')+' 变为 '+str(row['new'] if row['new'] is not None else '未纳入')+'。'+row['reason'])
    md+=['',d.get('history',''),'','表中结果由 replay.py 读取 config.json 实际计算。进入交付目录执行 python3 replay.py 可重建 deltas.json，逐条查看中间值、纳入判断和报告值。']
    (out/'methods.md').write_text('\n'.join(md)+'\n','utf8')
    publish(out,delivery,result)
    report_table(result)
    print('Records are embedded in config.json. Standalone replay: python3 replay.py config.json deltas.json. Source path is not needed.')
    if delivery:print('result.json status:',read(out/'result.json').get('status'))
    print(len(result['results']),'results and',len(result['variants']),'alternative protocols')
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('make.py JOB.json OUTPUT_DIR. See recipe.json. Optional delivery.case and delivery.result export result.json.')
    main(Path(sys.argv[1]),Path(sys.argv[2]))
