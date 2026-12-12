# 已有行号摘录时的导出方式

原始 PDF 或 JATS 请直接使用 [SKILL.md](SKILL.md) 中的 study.py 和 study.txt。以下方法只供手头已有编号摘录的情况。

先读 `/input/case.json`、`task.md` 和实际附件。确认本次 `case_id`、必须交付的文件、各字段类型以及证据位置。工作文件放 `/app/work`，实际结果和可编辑附件放 `/app/output`。

先整理能回答任务问题的实体、关系和证据。用 `rg -an` 搜索材料，取得从 1 开始的行号。直接在实体和关系中写 `"source_id": "paper-a", "quote_lines": [12, 14]`。原文带 `PAGE 1` 或 `=== PDF PAGE 1 ===` 等物理页标记时，来源只需 `{"id":"paper-a","text_path":"papers/a.txt","physical_page_markers":true}`。程序补齐引文、出处 ID 和位置。公式难从文本层核对时，可用紧邻的文字短引并另记公式号。

定位到双栏提取文本串行时，用 `python3 SKILL_DIR/source_text.py papers/a.pdf a-source.txt` 读取原生文本顺序，再从新文件找引文。校对引句两侧及所在栏，确定每条关系的证据属于同一段或同一表行。

按实际交付格式运行查询。回答跨方法或跨来源的问题时，若图用不同关系记录几类证据，把对应关系名一起放进 relation 数组。查询性能结论时，让结果命中有相同指标和相同评价协议的实际对照，例如同表同行的两项结果。题目要求查询返回差值时，在实际命中的比较边加 `difference`，填参照组 `reference`、比较组 `target` 和两者共用的 `unit`。两个组各填 `name`、`value`。还要求相对变化时，在这个对象内加 `"report_relative":true`。从查询输出核对两个组名、差值、单位和相对变化的分母。解释报告值如何生成时，让命中的关系记录实际使用的输入、公式或判定规则。引用拟合参数时，从原式或图注一起查回固定量、起算点及适用区间。

表值含 `±` 时，按原样保留读数和精度。使用“标准差”“标准误”等名称前，查当前表注或对应实验设置是否定义了该量。

题目要同时交 `nodes.json`、`edges.json` 和可执行的 `query.py` 时，用 `python3 SKILL_DIR/deliver_graph.py work.json output/A` 一次生成并运行，随后执行 `python3 output/A/query.py --check --summary`。复跑输出显示各案节点数、边数、查询命中数和出处，正文从最终复跑记录取数。需要两次实际导入时，在该案的 deliver_graph 命令后加 `--repeat-import`。交付包生成后先保存契约要求的 `result.json`，再按实际查询结果完成正文。更改关系后重新生成包即可。

如果契约在 `cases` 中列出案例 ID，导出时加 `--case-contract /input/case.json`。例如导出到 `output/A` 会把图和查询登记为 `result.json` 的 A 案部分结果。核对正文和本案其余产物后，运行 `python3 SKILL_DIR/record_case.py /input/case.json output/result.json A A/answer.md A/nodes.json A/edges.json A/query.py A/query-results.json --status completed`。文件列表按实际交付补齐，`--evidence` 可重复传入关键位置。

逐篇判断有没有直接对照时，从正文实验、附录和图注核查每篇。按实验变化的条件及对应设置值查找，例如同时搜索 `batch size`、`minibatch` 和 `batch-size`。仅找到一个固定设置时，先查是否还有另一组设置，再决定能否排除该论文。导出目录中的 `evidence/` 保留被引用的原文、行号和页标记，随图数据一起交付。用 `--repeat-import` 导出后执行 `python3 output/A/replay/check_import.py`，把路径换成本次交付对应的入口。命令核验已交图数据和回执，并用临时空库实际重导两遍。正文说明命令的起始位置并写下实际复跑结果。

开始实质操作后及时保存已核实的结果和 `result.json`。在 900 秒任务中，争取在 600 秒内写出第一版主要交付，保留最后一段时间检查文件和纠正关键错误。已有可靠结果逐步补齐。来不及的部分在规定字段写明范围与具体缺项。

先生成实际文件，再把相对 result.json 所在目录的路径写入 artifacts。核验程序检查已声明文件是否存在。把 `SKILL_DIR` 换成实际目录。题目还要求其他文件时，重复传入 `--artifact`。

```sh
python3 SKILL_DIR/check_output_contract.py /input/case.json /app/output/result.json --artifact actual-output.ext
```

程序通过后，按契约人工核对专业内容、引文和证据位置。参考示例仅用于理解程序输入。
