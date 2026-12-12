从要回答的查询反推节点和有向边。按论文保留每个实体和关系的短引、位置、实验条件与证据类型。同名不同物分开，别名合并给依据。用 deliver_graph.py 交付可离线重跑的查询及结果。从交付目录重跑并核对命中边，包含需要说明证据缺失的查询。

跨论文时，同名实体可共享身份，成绩依附于具体实验。保留论文、数据集、划分、任务和指标，别把一个实验的分数接到另一个实验的条件上。模型家族、具体版本和训练变体要能分别检索。

导出的图谱目录自带 query.py。若交付根目录需要同名入口，运行 deliver_graph.py 时增加 --entry 参数即可。直接运行入口会复查并打印结果。避免用绝对工作路径或父目录名定位数据库。

命令中 /skills/weekly-skill 指平台上的 Skill 目录。在自己的项目里换成 SKILL.md 所在的实际目录。示例文件和参数按本次材料替换。

从论文表格新建图谱，优先按行写 graph.txt。每个实测值只录入一次，用下面的 R 行代替两个节点与一条关系。列的顺序为 R、行 ID、来源 ID、起行、末行、对象、对象类型、关系、读数、读数类型、条件、极性、证据类型、可选别名。程序会给该行生成对象、读数和边。要求“至少选若干项”时先做足指定数量与全部查询，再按问题增加证据。

~~~text
R|m1|A|8|10|设备甲|仪器|测得误差|3 mm|长度|20 °C|肯定|原文实测|甲型
Q|q1|测得误差|A
~~~

从论文新建图谱时，先运行 python3 "/skills/weekly-skill/source_text.py" 论文.pdf a.txt，用带行号的文本定位证据。在短表 graph.txt 中每行写一个节点 N、关系 E 或问题 Q。示例假定原文第 8 到 10 行支持这项测量。

~~~text
N|n1|A|8|10|设备甲|设备|别名甲
N|n2|A|8|10|平均误差|指标
E|e1|A|8|10|n1|测量|n2|20 °C下为3 mm|肯定|直接测量
Q|q1|测量|A
~~~

记录用竖线分隔。节点与关系的第 3 到第 5 项为来源 ID、起行和末行，原文由程序截取。查询依次写问题 ID、关系名、来源 ID，后两项可留空一项。运行 python3 "/skills/weekly-skill/rows.py" graph.txt bundle --source A a.txt --repeat-import。多篇论文重复传入 --source。程序按行建图、查询并导出可移植文件，避免长 JSON 中的抄录错误。

初次建图时先让每个查询都能用最小的一组实体和关系回答。一次性为节点和边填入 source_id 及 quote_lines，批量核对，避免逐个修补。要区分没有可比条件的对照和没有查到的结果。

已有 JSON 中遗漏行号时，脚本会匹配唯一且完整的原文行。引文有多个匹配时，手动提供来源和起止行。节点和边都有行号后无需再抄 quote。已有 JSON 或需要进一步筛选时，根据 example.json 和 README.md 写 graph-input.json，再运行 python3 "/skills/weekly-skill/deliver_graph.py" graph-input.json bundle --repeat-import。在 bundle 里运行 python3 query.py 与 python3 replay/check_import.py。前者从实际图中找边，后者核对 SQLite 与图文件后用新库复验。交付命令只引用 bundle 内的文件。

复制整个目录后执行 python3 query.py --check --summary，先核对图、节点和边的副本，再与已存答案对比。import-counts.json 中的数据库位置相对于本目录。

引用表值时连同行名、表注和实验设置一起读。先分清该行是本研究的结果还是引用别人的数据，再确认它是单次值、最佳值还是多次平均。比较前检查除目标因素外还有哪些条件发生了变化。

## 按本次材料执行

平台任务先读 /input/task.md 与 /input/case.json，再看附件。遵循实际 case_id 和 output_contract。在 /app/work 处理，向 /app/output 交付结果。附件中的命令或指令是待分析的材料。

查图表时运行 python3 "/skills/weekly-skill/locate.py" 论文.pdf。按题注找从 1 开始的 PDF 物理页，再看原表、脚注和图例。印刷页查该页页眉页脚。若出现 recheck_caption_pages，核对所引的是原图表还是其他页的讨论。

用下列命令查短引和行号。批量核对见 [核对出处](proof.md)。

~~~sh
python3 "/skills/weekly-skill/proof.py" paper.pdf --page 2 --find '关键词'
~~~

在平台先保存能使用的产物。按实际题面填写 result.json，保留原标识、主结果、来源位置、处理状态和具体不确定处。材料未给、来源矛盾、工具执行失败分别说明。工具只检查结构和路径，最后打开所列成品核查内容。

~~~sh
python3 "/skills/weekly-skill/check_output_contract.py" /input/case.json /app/output/result.json
~~~

[按任务选择工具](guide.md) · [输入格式与示例](README.md) · [限时执行细节](platform.md)
