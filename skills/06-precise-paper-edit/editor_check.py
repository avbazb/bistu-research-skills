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
    for i,s in enumerate(text.splitlines(),1):
        if re.search('不能概括为|不足以断言|无法据此断言|不足以据此|不宜据此',s) and re.search(r'\d',s):
            notes.append(dict(line=i,text="review_scope",review='检查是否已写明数据所指的样本和条件。若是，把反驳旧稿的文字移入 changes，合并重复的高低判断。'))
    for i,line in enumerate(text.splitlines(),1):
        for sentence in re.split(r'[。！？]',line):
            if re.search(r'(?:均为|均受|均在|均接受|都为|都在|共同接受|均施加|相同的|均使用|均有).{1,480}(?:未受|未加|不接受|未用|未施|未处理|空白组|未施用|未使用|无处理|未进行|没有接受)',sentence):
                notes.insert(0,dict(line=i,text='quantifier_scope',review='把“均”所在条件代入后面提及的每一组。若例外组也在句中，单列例外组，再点名共享该条件的组。'))
                break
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
    return notes[:10]


def listed(folder,files):
    findings={}
    for name in sorted(files):
        path=(folder/name).resolve()
        if path.is_relative_to(folder) and path.is_file() and path.suffix.lower() in ('.md','.txt') and not re.search(r'audit|change|readme|review|log|evidence|sources|diff|附录|说明|核查|审校|依据|记录',path.stem,re.I):
            hints=review(path.read_text(encoding='utf8',errors='replace'))
            if hints:findings[name]=hints
    return findings

