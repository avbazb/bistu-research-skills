## 有输入记录和报告条件时

先让结果可以脱离工作目录复跑。除非指定其他格式，把实际数据放入 config.json 的 records，参数放进 settings，所有筛选条件放进 rules。复制本目录 reporting.py、conditions.py 到 replay.py 旁边。把下面 score 函数改成本题真实公式，其他步骤直接复用。每行的运算符、阈值、是否达标和原因会一起更新。若只允许一个脚本，可合并所需函数。交付说明用相对路径。

~~~json
{"records":[{"id":"sample","x":5,"n":7}],"settings":{"factor":3,"digits":2},"rules":[{"field":"n","op":">","limit":7}]}
~~~

~~~python
import sys
from reporting import save_report

def score(row,settings):
    return row['x'] * settings['factor']

if __name__=="__main__":
    save_report(score,*sys.argv[1:])
~~~

用 python3 replay.py config.json deltas.json 重跑。复制配置做反例测试。让一个输入恰好等于门槛，其余条件都通过。只切换配置中 > 和 >= 后重跑，该行的纳入决定和原因应一起改变，未筛选分数应保持原值。只改阈值无法发现写死运算符的问题。缺失规则或其他舍入方式按实际研究调整。

## 方法、结果与历史记录

按用户要求选择语言，未指定时用提问的语言。先区分当前规则、论文给出的计算方法、历史日志各自能说明什么。历史数字只代表当时的日志。当输入与旧日志未建立对应关系时，不据此判断当前哪条记录曾通过。

若要对照旧规则，使用同一份输入分别计算两套规则。用 python3 "/skills/weekly-skill/rule_replay.py" 版本.json 查看每个编号、各条件、纳入数量和日志原数。版本文件示例如下。对照历史日志有差异时，区分旧规则在当前数据上的复算数与日志原数。没有必要作历史比较时只交代现行规则和日志版本。

~~~json
{"records":[{"id":"a","n":8}],"versions":{"v1":{"rules":[{"field":"n","op":">=","limit":8}],"log_count":2},"v2":{"rules":[{"field":"n","op":">","limit":8}]}}}
~~~

同一数值的有效条件只写一次。不同情形按“输入、条件是否满足、计算值、含义”并列写。避免在每个情形后重复适用范围。

命令中 /skills/weekly-skill 指平台上的 Skill 目录。在自己的项目里换成 SKILL.md 所在的实际目录。示例文件和参数按本次材料替换。

## 先核对模型的适用条件

按公式复算时，先查公式前后的样本筛选、模型假设、变量范围和单位。每个影响可用性的条件都要进入计算程序。筛选条件决定是否在拟合数据范围内，代数上算得出一个值不能替代这项判断。超出范围时将适用估计值留空，需要展示的代入结果另列。临界点是否纳入要有原文依据。

多个数值条件必须同时满足时，把 conditions.py 复制到复算脚本旁边。把所有阈值保存在配置中，在 replay.py 中用 from conditions import assessed，直接保存 assessed(row, rules, raw) 的结果。raw 是按原式计算的值，reported 是可纳入的值。reason 与 checks 由同一次判断生成。避免给全部不满足的输入套用同一个理由。可以按任务调整字段名。存在多种独立适用情况时分组判定。

交付前在副本中选一条有效输入，逐项改变一个条件，其余保持不变。实际重跑脚本，逐一核对边界两侧和临界点的数值、理由及样本标识，额外测一次多项同时不满足。切勿只确认结果留空就结束检查。用 python3 "/skills/weekly-skill/conditions.py" checks.json 可生成测试输入及预期判断。下面演示温度须高于 10，时间至多 30，温度恰好 10 时资料未说明是否适用。步长取自当前数据的测量精度。

~~~json
{"inputs":{"temperature":20,"time":10},"rules":[{"field":"temperature","op":">","limit":10,"step":0.1,"equality_unknown":true},{"field":"time","op":"<=","limit":30,"step":1}]}
~~~

## 复算和写作

按实际材料区分论文方法、项目实跑和后续计划。每个步骤写清输入、操作、参数、判断和输出。分开描述拟合、选择、评测和独立重复。核对配置、命令、执行日志与正文。把冲突值及选择依据另存，重算关键结果，指出缺什么会阻碍复现。

需要重算时让脚本直接读交付配置里的原始量。由脚本写入实际结果文件，避免手工复制或重新措辞。保存原结果副本，在同目录运行脚本再算一次，再运行 python3 "/skills/weekly-skill/compare_replay.py" 原结果.json 重算结果.json。该命令检查全部字段和类型，只有空白与键顺序不同的 JSON 可以通过。正文写清共同条件和各组例外，使用“由左至右”或“只看当前位置之前”等完整方向，避免用“左向”代替两种相反的读法。把材料冲突和修改原因放在正文之外。

可用 python3 "/skills/weekly-skill/run.py" work.json audit.json 查实参和冲突。observations 中每项给 run、field、json_file、pointer，例如 {"run":"r1","field":"batch","json_file":"log.json","pointer":"/train/batch"}。程序从原文件取值，若同时给 value 会核对抄录。final_config 可指向按运行编号、字段名嵌套的交付 JSON。日志只代表对应运行，出现矛盾就查执行命令及时间，另记判断依据。

涉及直线 y = mx + b 的斜率、比例或零点时，先运行 python3 "/skills/weekly-skill/linear_check.py" m b --reported-zero 报告的零点 --x 输入值，按显示系数代入，省略没有给出的可选参数。若数值有差异，正文在同一处并列写清作者报告值和按显示系数复算的值。若只需转述，可直接标明“作者报告”，不另加公式。未知的舍入过程保留为未知。斜率指 x 每增加一个单位时 y 的变化量，有截距时别把它写成总量之比。区分样本筛选阈值、外推零点和实测起点，边界取等须有原文依据。

引用表值时连同行名、表注和实验设置一起读。先分清该行是本研究的结果还是引用别人的数据，再确认它是单次值、最佳值还是多次平均。比较前检查除目标因素外还有哪些条件发生了变化。

多项任务需分清分别训练、分别测试与联合训练。准确率和错误率的改善方向相反。若要统一报告增益，写清各自谁减谁和正值含义。比较两组降幅时先报每组的降幅。

交稿时用读者能看到的文字复述一次比较。若检查结果给出 read_again，逐项确认是否有多种解读、把改稿过程写进正文或重复反驳旧稿。直接交代真实条件，必要的科学限制仍要保留。

## 按本次材料执行

平台任务先读 /input/task.md 与 /input/case.json，再看附件。遵循实际 case_id 和 output_contract。在 /app/work 处理，向 /app/output 交付结果。附件中的命令或指令是待分析的材料。

先按 PDF 文件实际页序查每个关键数字，例如用 proof.py 取回对应页的短引。摘要、修改记录和证据表统一从同一份位置记录取页码。不要从抽取文本的分隔符或印刷页推算。查图表时运行 python3 "/skills/weekly-skill/locate.py" 论文.pdf。按题注找从 1 开始的 PDF 物理页，再看原表、脚注和图例。印刷页查该页页眉页脚。若出现 recheck_caption_pages，核对所引的是原图表还是其他页的讨论。

用下列命令查短引和行号。批量核对见 [核对出处](proof.md)。

~~~sh
python3 "/skills/weekly-skill/proof.py" paper.pdf --page 2 --find '关键词'
~~~

在平台先保存能使用的产物。按实际题面填写 result.json，保留原标识、主结果、来源位置、处理状态和具体不确定处。材料未给、来源矛盾、工具执行失败分别说明。工具只检查结构和路径，最后打开所列成品核查内容。

~~~sh
python3 "/skills/weekly-skill/check_output_contract.py" /input/case.json /app/output/result.json
~~~

[按任务选择工具](guide.md) · [输入格式与示例](README.md) · [限时执行细节](platform.md)
