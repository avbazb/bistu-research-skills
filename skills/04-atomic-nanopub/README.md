# 微型出版物

[官方题面](https://play.bohrium.com/challenge/product-arena-09-0e8befd4/guide)

把一句话里的不同结论拆开，又让各自的条件跟着走。证据和整理者分开放，导出可解析的 TriG。这样能单独核实某条断言，也能查到原文是谁写的、记录是谁整理的。

## 开始使用

将整个目录加载为 Skill，按 [操作步骤](SKILL.md) 处理材料。在此目录内执行以下自编示例。示例把结果和执行记录写入当前目录，请为自己的任务另选输出名。

~~~sh
python selftest.py
python run.py example.json audit.json
python make.py recipe.json trial-output
~~~

自测会核对四个关联图、作者归属和相邻行差值，检查数字子串误匹配。示例数据见 [example.json](example.json)。脚本用 Python 3.12 验证。处理 PDF 时使用 PyMuPDF 1.23 或更新版。可选安装 jsonschema 以核对更完整的本地输出约束。读回 TriG 和运行自测需要 RDFLib 7。相对路径从运行命令的目录解析。

## 输入与输出

claims 各项需字符串 id、subject、relation、object、scope、polarity、source、location、quote、creator。输出 records 和 trig。内容变化会生成新标识，修订时保留前后映射。

安装 RDFLib 7 后，运行 `python read_back.py first.trig second.trig --output readback.json`。程序逐个读取实际文件，返回各头图的断言、来源和出版信息。[Nanopublication 指南](https://nanopub.net/docs/guidelines/)

用 `python export_records.py work.json output` 可按 claims 顺序生成独立 TriG，并将各文件读回为同一个 `readback.json`。读回结果中含文件名和原记录 ID。运行需要 RDFLib。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请将示例测量结果导出为一条可回查的微型出版物。

示例答复

断言为传感器 A 在 20 °C 下的平均误差为 3 mm。来源为 D1 第 2 页表 1 的 A 行。将工具输出的 trig 字段解码后写入 measurement.trig，四个图分别记录关联、断言、来源和整理信息。

## 复核实际交付文件

用 python3 "/skills/weekly-skill/export_records.py" claims.json records。输入参考 example.json。每条断言的 source 填论文标识，creator 填本次整理者。补上顶层 sources 以关联题名、作者、年份与版本。用 kind 标出 observed、derived 或 interpretation，派生值给出 derivation 与各输入的证据。

示例中的 /skills/weekly-skill 请换成当前 Skill 的目录。[逐项复查引文和成品](proof.md)。

sources 为数组，每项含 id、title、authors 数组、year、version。可用原文标识作 id。未报告的字段按实际情况写明，勿凭文件名猜版本。多篇材料中的每段证据使用对应的 source。

遇到“前一行、最后一项、相对某组”的比较，先按原表顺序列全行名，写出两个操作数各自的行名和列名。可用 python3 "/skills/weekly-skill/derive.py" observations.json claims.json 从行序生成差值和两处来源，再导出 TriG。每条短引只摘连续原文，分开的片段另列 evidence。

在原始 claims 外加入 comparisons 数组，示例为 [{"id":"change","order":["u","v","w"],"reference":"previous","target":"last","unit":"mm","scope":"同温度同仪器","creator":"示例整理人"}]。order 使用指定范围内原表的行序，target 可填 last 或行 ID，reference 可填 previous 或行 ID。两个输入的 relation 与 source 应一致，object 或 reported_value 为原表中的数字。差值方向固定为目标减参照。

一次交付 JSON 与 TriG 时运行 python3 export_records.py example.json new-output --bundle --count 1。涉及差值时，用 SKILL.md 中的 comparisons 定义，输入仅列原始观测。程序按请求条数核对并实际读回。若目录里有旧版多出的 TriG，另选一个空目录。
