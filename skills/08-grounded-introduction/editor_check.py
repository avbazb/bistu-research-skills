"""Point to editorial comments that may have been left in a clean paper."""
import re
from pathlib import Path


def review(text):
    checks=[
      (r'\[(?:plan|task|own|proposal|项目计划|本项目)\]', '若该标记指项目任务书，把依据留在来源映射，正文直接写出研究计划。'),
      (r'不臆|不应作为|不能把|并非实测|不表示|不能仅凭|不等同|两者不可混同|不虚构|不代表独立|不能据此|不可将|不声称|不构成|不能视|不作(?:为)?[推猜]|故删除|而不是[“"]|不能默认|不要把|不能自动|不能据本|并非本次|基线|不能归为|不预断|尚未开跑|not to be confused|cannot conclude',
       '若这是编辑说明或对旧说法的反驳，移到修改记录。正文直接写已经核实的范围和结论。'),
      (r'左向|右向|前者|后者|这两者|上述两种|他们|该模块|两者都|两者无','存在多个可能先行词或方向时，改写为具体对象与操作。'),
    ]
    notes = [{'line':i,'text':m.group(),'review':note} for i,s in enumerate(text.splitlines(),1)
            for pattern,note in checks if (m:=re.search(pattern,s,re.I))][:8]

    for n,s in enumerate(text.splitlines(),1):
        for clause in re.split(r'[。！？\n]',s):
            if re.search(r'\d\s*%?\s*±\s*\d',clause) and not re.search(r'标准差|标准误|区间|未定义|未标|未说明|\b(?:sd|std|se|ci)\b',clause,re.I):
                notes.append(dict(line=n,text="±",review='查表注和邻近段落，写出第二个数字的含义。确认最佳值和均值分别有标签。'))
            if re.search(r'(?i)截距|零点',clause) and re.search(r'\d+\.\d+',clause) and not re.search('作者|论文|报告|显示|印刷|复算|原文',clause):
                notes.append(dict(line=n,text="截距或零点",review='注明是文献报告值还是按显示系数复算的值，对照式中数字核对。'))
    if re.search('准确率|正确率|精确率|召回率|accuracy|recall',text,re.I) and re.search('错误率|误差率|损失值|error rate|loss',text,re.I) and re.search('增益方向|方向一致|改善方向|得分差|配对差|平均增益|平均改进|average gain',text,re.I) and not re.search('减去|正值|越低|越高|方向统一|positive (?:value|gain)',text,re.I):
        notes.append(dict(line=1,text="direction_of_change",review="明确每个指标的改善方向。若统一报告增益，给出每个差值的被减数和减数。"))
    if re.search('组件|部件|消融|干预|干預|处理效应',text) and re.search(r'同时改变|整体系统|多项设置|多个因素|不止一个因素|多项条件一起|还换了',text):
        notes.append(dict(line=1,text='check_comparator',review='若目标是估计单项改动，查同一篇论文的消融表或配对实验。能找到更直接的比较时更换例证。'))
    if re.search('跨任务一致|普遍改善|跨任务保持|均有提升',text) and not re.search('同号|方向|幅度|均为正|均大于|分别提高|均降低|均下降|均提升|正值',text):
        notes.append(dict(line=1,text='define_consistency',review='“一致”指符号相同还是幅度接近？给出判定方法。'))
    if re.search(r'等(?:人)?的|等(?:人)?(?:报告|发现|比较)|et al\.',text,re.I) and not re.search(r'\b(?:19|20)\d{2}\b|(?:19|20)\d{2}年|\[\d+\]',text):
        notes.append(dict(line=1,text='author_year',review='按目标引文格式检查每项研究。作者年份制要把年份放在作者旁，按给定版本核对。'))
    # A plural count needs an explicit inventory. A selective example can be identified as such.
    count=re.compile(r'([二两三四五六七八九]|[2-9])\s*(?:个|项|种|组)\s*(?:[A-Za-z-]+\s*)?(指标|模型|方法|任务|算法|试件|数据集|处理|方案|实验|配置)')
    for found in count.finditer(text):
        amount=found.group(1)
        n=int(amount) if amount.isdigit() else {'二':2,'两':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9}[amount]
        region=text[max(0,found.start()-350):found.end()+220]
        if n>=3 and re.search(r'\d+\.\d+',region) and not re.search('其中|举例|例如|仅列|节选',region):
            notes.insert(0,dict(line=text.count('\n',0,found.start())+1,text='verify_list',
                         review=f'核对正文声称的 {n} 项{found.group(2)}。把名称和两端数值逐一对应。只选部分时明确列了哪几项。'))
            break
    if re.search(r'(?:19|20)\d\d[）)]',text):
        internal=re.findall(r'\[([A-Za-z][A-Za-z0-9_-]{0,14})\]',text)
        if internal:
            notes.insert(0,dict(line=1,text='source_key',review='检查作者年份后多余的工作代号，仅将内部标识保留在证据表。',keys=sorted(set(internal))))
    return notes[:10]


def listed(folder,files):
    findings={}
    for name in sorted(files):
        path=(folder/name).resolve()
        if path.is_relative_to(folder) and path.is_file() and path.suffix.lower() in ('.md','.txt') and not re.search(r'audit|change|readme|review|log|evidence|sources|diff|附录|说明|核查|审校|依据|记录',path.stem,re.I):
            hints=review(path.read_text(encoding='utf8',errors='replace'))
            if hints:findings[name]=hints
    body=folder/"intro.md"
    mapping=folder/"sources.json"
    if body.is_file() and mapping.is_file() and not body.is_symlink() and not mapping.is_symlink():
        import json
        try:
            data=json.loads(mapping.read_bytes())
            rows=data.get('claims',[]) if isinstance(data,dict) else []
            paper=body.read_text(encoding="utf-8-sig")
            for row in rows if isinstance(rows,list) else []:
                if isinstance(row,dict) and row.get('text') and str(row['text']).strip() not in paper:
                    findings.setdefault("sources.json",[]).append(dict(claim=row.get("id"),review="映射的句子在成稿中找不到。按成稿同步原句和引文位置。"))
        except (OSError,ValueError):
            findings["sources.json"]=[dict(review="来源表或正文无法读回，核对文件和编码。")]
    return findings

