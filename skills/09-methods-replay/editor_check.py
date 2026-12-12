"""Point to editorial comments that may have been left in a clean paper."""
import re
from pathlib import Path


def review(text):
    checks=[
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
    return notes[:10]


def listed(folder,files):
    findings={}
    for name in sorted(files):
        path=(folder/name).resolve()
        if path.is_relative_to(folder) and path.is_file() and path.suffix.lower() in ('.md','.txt') and not re.search(r'audit|change|readme|review|log|evidence|sources|diff|附录|说明|核查|审校|依据|记录',path.stem,re.I):
            hints=review(path.read_text(encoding='utf8',errors='replace'))
            if hints:findings[name]=hints
    return findings

