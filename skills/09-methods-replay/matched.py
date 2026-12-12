"""Aggregate only unambiguous matched observations, retaining audit rows and original precision."""
import json,sys,csv
from decimal import Decimal as D, ROUND_HALF_UP, InvalidOperation
from pathlib import Path
from collections import defaultdict

def same(x,y):
    if x is None or y is None:return x is y
    try:return D(str(x))==D(str(y))
    except InvalidOperation:return str(x).strip()==str(y).strip()

def run(cfg):
    plan=cfg['paired']
    arm=plan['group'];metric=plan['metric'];keys=plan['match'];labels=list(map(str,plan['arms']))
    if len(labels)!=2 or len(set(labels))!=2 or not keys:raise ValueError('choose two distinct arms and at least one matching field')
    scale=D(str(plan.get('scale',1)))
    digits=int(cfg['settings']['digits'])
    def rounded(x):return str(x.quantize(D(1).scaleb(-digits),rounding=ROUND_HALF_UP))
    index=defaultdict(lambda:defaultdict(list));records=[]
    for line,r in enumerate(cfg['records'],1):
        group=str(r.get(arm,''))
        failures=[]
        for k,limit in plan.get('where',{}).items():
            if not same(r.get(k),limit):failures.append(f'{k}={r.get(k)}, 需要 {limit}')
        if group not in labels:failures.append(f'未选择的组 {group}')
        key=tuple(str(r.get(k,'')).strip() for k in keys)
        if not all(key):failures.append('配对字段缺失')
        try:
            x=D(str(r.get(metric)))*scale
            if not x.is_finite():raise InvalidOperation
        except InvalidOperation:
            x=None;failures.append('读数缺失')
        entry=dict(id=r.get(plan.get('id','id'),str(line)),source_index=line,match=dict(zip(keys,key)),group=group,
                   raw_score=str(x) if x is not None else None,eligible=False,reported_score=None,reason='。'.join(failures))
        records.append(entry)
        if not failures:index[key][group].append(entry)
    pairs=[];left=[];right=[]
    for key,rows in index.items():
        if any(len(rows[g])!=1 for g in labels):
            reason='；'.join(f'{g} 有 {len(rows[g])} 条记录' for g in labels if len(rows[g])!=1)
            for group in rows.values():
                for entry in group:entry['reason']='无法唯一配对，'+reason
            continue
        a,b=[rows[g][0] for g in labels]
        for item in [a,b]:
            item.update(eligible=True,reported_score=rounded(D(item['raw_score'])),reason='纳入同一组配对')
        x,y=map(D,[a['raw_score'],b['raw_score']])
        left.append(x);right.append(y)
        pairs.append(dict(match=dict(zip(keys,key)),reference_id=a['id'],target_id=b['id'],reference=rounded(x),target=rounded(y),difference=rounded(y-x)))
    def stats(xs):
        if not xs:return dict(n=0,mean=None,sample_sd=None)
        m=sum(xs)/len(xs)
        sd=(sum((x-m)**2 for x in xs)/(len(xs)-1)).sqrt() if len(xs)>1 else None
        return dict(n=len(xs),mean=rounded(m),sample_sd=rounded(sd) if sd!=None else None)
    return dict(results=records,variants=[],pairs=pairs,
                summary={'reference':stats(left),'target':stats(right),'difference':stats([b-a for a,b in zip(left,right)])})

def write_methods(cfg,result,output):
    p=cfg['paired'];a,b=p['arms'];title=p.get('label',p['metric']);unit=p.get('unit','')
    summary=result['summary'];left,right,diff=[summary[k] for k in ['reference','target','difference']]
    sections=['# 方法与实验',cfg.get('source',''),cfg.get('method',''),cfg.get('protocol','')]
    sections.append('以'+ '、'.join(p['match'])+'匹配两组观测，每个匹配项在两组中各保留一条有效记录。样本标准差采用 n−1 作分母。差值按第二组减第一组计算，汇总后再四舍五入。')
    if diff['n']:
        def display(stat):return stat['mean']+unit+('，样本标准差为 '+stat['sample_sd']+unit if stat['sample_sd']!=None else '')
        sections.extend(['## 配对结果',f"共有 {diff['n']} 对记录。{a} 组的{title}均值为 {display(left)}。{b} 组为 {display(right)}。{b} 组减 {a} 组的平均差为 {display(diff)}。"])
        lines=['| 匹配条件 | '+str(a)+' | '+str(b)+' | 差值 | 两组运行编号 |','|---|---:|---:|---:|---|']
        for r in result['pairs']:
            desc='，'.join(f'{k}={v}' for k,v in r['match'].items())
            lines.append(f"| {desc} | {r['reference']} | {r['target']} | {r['difference']} | {r['reference_id']} / {r['target_id']} |")
        sections.append('\n'.join(lines))
    else:sections.append('现有记录中没有完整配对。')
    def safe(x):return str(x).replace('|',r'\|').replace('\n',' ')
    fields=list(dict.fromkeys([*p['match'],*p.get('where',{}),p['group'],p['metric']]))
    def table(headers,rows):
        body=[headers,['---']*len(headers)]+rows
        return '\n'.join('| '+' | '.join(safe(v) for v in line)+' |' for line in body)
    rows=[]
    for r,raw in zip(result['results'],cfg['records']):
        ref=cfg.get('input_name','config.json records')+' #'+str(r['source_index'])
        rows.append([ref,r['id'],*[raw.get(k,'缺记录') for k in fields],r['reason']])
    sections+=['## 逐项来源','记录序号从第一条数据开始计。下表保留输入文件中的原始读数，计算时乘以 '+str(p.get('scale',1))+'。',table(['来源与序号','运行编号',*fields,'处理依据'],rows)]
    if cfg.get('origins'):
        sections.append(table(['项目','采用内容','文件与位置','采用依据'],[[r['item'],r['value'],r['source'],r['basis']] for r in cfg['origins']]))
    reasons=[str(r['id'])+'　'+r['reason'] for r in result['results'] if not r['eligible']]
    if reasons:sections.extend(['## 排除记录','\n'.join('- '+t for t in reasons)])
    sections.extend([cfg.get('history',''),cfg.get('boundary',''),'执行 python3 replay.py 可从 config.json 重算配对、均值和样本标准差。'])
    (output/'methods.md').write_text('\n\n'.join(t for t in sections if t)+'\n',encoding='utf8')
    with (output/'pairs.csv').open('w',encoding='utf8',newline='') as f:
        writer=csv.writer(f);writer.writerow([*p['match'],'reference_id','target_id',a,b,'difference'])
        for v in result['pairs']:writer.writerow([*v['match'].values(),v['reference_id'],v['target_id'],v['reference'],v['target'],v['difference']])

if __name__=='__main__':
    base=Path(__file__).resolve().parent
    cfg=Path(sys.argv[1]) if len(sys.argv)>1 else base/'config.json'
    out=Path(sys.argv[2]) if len(sys.argv)>2 else base/'deltas.json'
    data=json.loads(cfg.read_text(encoding='utf-8-sig'));report=run(data)
    out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
