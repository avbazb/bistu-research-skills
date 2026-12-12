# 文献知识图谱构建

[官方题面](https://play.bohrium.com/challenge/product-arena-10-760d1a0b/guide)

直接从多篇论文的段落构建图谱，见 [多论文证据与查询](studies.md)。运行 python study.py study.txt demo 可复现同名消歧、线性拟合和指标比较。处理 JSON 只用 Python 标准库。下文也说明已有节点、边和表格的用法。

## 开始使用

将整个目录加载为 Skill，按 [操作步骤](SKILL.md) 处理材料。在此目录内执行以下自编示例。示例把结果和执行记录写入当前目录，请为自己的任务另选输出名。

~~~sh
python selftest.py
python run.py example.json audit.json
python make.py recipe.json trial-output
~~~

自测会在新路径重跑查询和两次导入，模拟节点证据缺失、重复引文和副本被改动。示例数据见 [example.json](example.json)。脚本用 Python 3.12 验证。处理 PDF 时使用 PyMuPDF 1.23 或更新版。可选安装 jsonschema 以核对更完整的本地输出约束。相对路径从运行命令的目录解析。

## 输入与输出

## 已有图谱的字段

nodes 使用 id、name、type、location、quote、可选 aliases。edges 使用 id、from、to、relation、scope、polarity、location、quote。query 可给 term（名称或 ID）、direction（in 或 out）、relation、scope、polarity。hits 返回一跳及两端证据，ambiguous 列候选。

如需核对引文，传入 sources 数组。每项含论文 id、原文 text_path 和 paragraphs。paragraphs 的键是段落 ID，值是从 1 开始的行号范围 `[首行, 末行]`。若材料已按段落提供，可省略 text_path 并保存原文段落字符串。每个节点和每条边补 source_id、paragraph_id，由程序在对应段落查找 quote。引文中的换行和连续空格会合并。引文是否支撑关系仍需按原文判断。

材料已有行号时，可以只填来源的 id、text_path，以及记录的 source_id、quote_lines。程序用所选行生成引文和出处 ID。文本以 `PAGE 1` 或 `=== PDF PAGE 1 ===` 标出物理页码时，再在来源填 `"physical_page_markers": true`，以便输出页码。

批量一跳查询在同一输入中用 queries 数组。每项给唯一 id 和单条 query 的参数，可另外按 source_id 过滤。用 run.py 将结果写到同一个 JSON，query_results 中的各 id 对应各请求。

需要交付可重跑的查询时，在原文相对路径有效的目录运行 `python SKILL_DIR/deliver_graph.py work.json output`。整份输出目录可以移动，目录内的 `evidence/` 保存已引用的原文和位置。运行 `python output/query.py --check --summary`，比对复算结果并查看边 ID、方向和出处。要复核某项正文引用的查询，可用 `python output/query.py --check --query-id 查询名`，程序会显示该查询的来源及结果。任务要求验证重复导入时，在导出命令末尾加 `--repeat-import`，再运行 `python output/replay/check_import.py` 从空库复算两次。

边可带 `"difference": {"reference": {"name": "A", "value": 24}, "target": {"name": "B", "value": 18}, "unit": "%", "reported": -6, "report_relative": true}`。查询返回 `computed_difference`。本例中 B 比参照 A 低 6 个百分点，相对 A 下降 25%。`reported` 和 `report_relative` 均可省略。参照值为零时，结果中的相对变化为 null。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请查探头甲测了哪个指标，给出条件和出处。

示例答复

探头甲对应 sensor A。文献报告了它在 20 °C 下的平均误差，数值为 3 mm。沿有向边 e 可回查 D1 第 2 页表 1 的 A 行。

## 字段补充

需要增量导入时，边可加 source、version、evidence_type、supersedes 字段，均为字符串，supersedes 为空串表示首次记录。用 source、version、location 和关系内容确定去重键。工具保留附加字段；导入程序由执行者按实际数据格式实现。

## 复核实际交付文件

先根据 example.json 和 README.md 写 graph-input.json，再运行 python3 "/skills/weekly-skill/deliver_graph.py" graph-input.json bundle --repeat-import。在 bundle 里运行 python3 query.py 与 python3 replay/check_import.py。前者从实际图中找边，后者核对 SQLite 与图文件后用新库复验。交付命令只引用 bundle 内的文件。

示例中的 /skills/weekly-skill 请换成当前 Skill 的目录。[逐项复查引文和成品](proof.md)。

复制整个目录后执行 python3 query.py --check --summary，先核对图、节点和边的副本，再与已存答案对比。import-counts.json 中的数据库位置相对于本目录。

从论文新建图谱时，先运行 python3 "/skills/weekly-skill/source_text.py" 论文.pdf a.txt，用带行号的文本定位证据。在短表 graph.txt 中每行写一个节点 N、关系 E 或问题 Q。示例假定原文第 8 到 10 行支持这项测量。

~~~text
N|n1|A|8|10|设备甲|设备|别名甲
N|n2|A|8|10|平均误差|指标
E|e1|A|8|10|n1|测量|n2|20 °C下为3 mm|肯定|直接测量
Q|q1|测量|A
~~~

前三类记录用竖线分隔。节点与关系的第 3 到第 5 项为来源 ID、起行和末行，原文由程序截取。查询依次写问题 ID、关系名、来源 ID，后两项可留空一项。运行 python3 "/skills/weekly-skill/rows.py" graph.txt bundle --source A a.txt --repeat-import。多篇论文重复传入 --source。程序按行建图、查询并导出可移植文件，避免长 JSON 中的抄录错误。
