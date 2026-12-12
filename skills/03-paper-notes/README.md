# 文献总结与结构化笔记

[官方题面](https://play.bohrium.com/challenge/product-arena-06-6d8cf72b/guide)

保留论文自己的章节顺序，每条笔记把发现、条件、原因和出处放在一起。可以按主题检索，也能查出哪些章节被漏掉、哪些摘录在原文找不到。

## 开始使用

将整个目录加载为 Skill，按 [操作步骤](SKILL.md) 处理材料。在此目录内执行以下自编示例。示例把结果和执行记录写入当前目录，请为自己的任务另选输出名。

~~~sh
python selftest.py
python run.py example.json audit.json
python make.py recipe.json trial-output
~~~

自测会更改一份查询答案，验证能否识别并由笔记重建，同时检查小数值是否有原文依据。示例数据见 [example.json](example.json)。脚本用 Python 3.12 验证。处理 PDF 时使用 PyMuPDF 1.23 或更新版。可选安装 jsonschema 以核对更完整的本地输出约束。相对路径从运行命令的目录解析。

## 输入与输出

sections 为带 id、text 的章节数组。notes 每项给 id、section、kind、claim、conditions、location、quote、tags。query 可检索全部字段。outline 保留输入顺序，uncovered 列出尚无笔记的章节。

PDF 任务可用 `python source_pages.py paper.pdf sources.json 2 3 --show-lines` 显示物理第 2、3 页的行号。在 `work.json` 中为各证据页填 `sections` 的 `id`、`pdf`、`page`，再填 `notes`，使用 `evidence` 内的 `section` 和 `lines` 直接摘录原文。`query` 按字面子串匹配。需要同时按组别和指标筛选时，给记录加 `facets`，给问题加 `queries`，字段见 SKILL.md 或 guide.md。

查询结果较长时，可用 `python run.py notes.json search-results.json --summary`，终端会列出各查询命中的条目 ID、出处及待核引文。完整记录仍写入同一文件。

需要分别验证每个问题时，在命令后加 `--query-id Q1`，并为各次执行指定不同的输出路径。结果只包含指定查询的命中、来源检查和复核提示。

需要一次保存多问的独立结果时，运行 `python run.py output/A/notes.json output/A/search-results.json --split-queries output/A --summary`。程序复用同一份已读入的证据，按笔记中查询的先后顺序写 `query-01.json`、`query-02.json` 等。每个文件只含一问及其命中，回执记录问题编号和输入、输出的哈希。交付时按题目列出所需文件。

如果任务明确要求每个问题检索到笔记，在命令后加 `--require-hits`。有查询返回空列表时仍写查询文件，执行记录标为 `incomplete` 并列出空查询的编号，程序退出码为 1。允许空结果的查询沿用默认命令。

交付前可运行 `python check_output_contract.py case.json output/result.json --query-files A/notes.json A/search-results.json`。两个路径从 result.json 所在目录解析。程序通过执行记录检查笔记和查询结果是否来自同一次运行。一个案例有多份查询文件时，每份加一次 `--query-files`。

契约在 `cases` 中列出案例 ID 时，可在最终查询命令上加 `--case-contract case.json --answer output/A/answer.md`。命令在运行查询后更新 `output/result.json`，记录本案说明、笔记、查询、回执和命中位置。这里 `notes.json` 和查询都在 `output/A/`，目录名 `A` 等于案例 ID。修改笔记后重跑同一条命令。空查询会把本案状态写为 `partial`，其余案例的状态保持原样。

原文用阈值 `q` 将区间 `[L, U]` 改成 `[L−q, U+q]` 时，可用 `check_order_statistic.py` 一起算阈值和区间。观测值 y 落入新区间的条件是 `max(L−y, y−U) ≤ q`。例如 `python check_order_statistic.py auto 1 2 3 7 --minimum-coverage 4/5 --symmetric-interval 10 11` 得升序第 4 位、阈值 7 和区间 `[3, 18]`。要把结果填进笔记，可加 `--render draft.md answer.md`，草稿中的阈值用 `{{calc:cutoff_operation.threshold}}`，两个端点用 `{{calc:selected_interval.lower}}` 和 `{{calc:selected_interval.upper}}`。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请把示例结果整理成一条可检索笔记。

示例答复

问题为传感器 A 在什么条件下测得多大的平均误差。记录为 20 °C、3 mm，出处为 D1 第 2 页表 1 的 A 行，检索词为“误差”。

## 字段补充

kind 表示内容类型，例如 measurement、method、theory、interpretation。证据来自谁另用 origin 字符串，取作者报告、引述他人、读者推断、独立复算之一。工具会保留附加字段。层级可用章节路径如 4/4.1 作为 section ID；outline 只按该 ID 关联笔记。

## 复核实际交付文件

需要脱离工作目录检索时，运行 python3 "/skills/weekly-skill/notebook.py" notes.json bundle。按 example.json 准备 sections 和 notes。额外在 queries 中为每个问题给 id、text 或 where 筛选条件。交付目录里的 query.py 可直接复查。

示例中的 /skills/weekly-skill 请换成当前 Skill 的目录。[逐项复查引文和成品](proof.md)。

answers.json 是程序输出，保留完整查询结果。想精简显示时另外写摘要。修改输入笔记后在交付目录运行 python3 query.py --write 重新生成。进入 bundle 执行 python3 query.py --check 比对保存的结果，或用 python3 query.py --text 关键词 查新问题。没有命中时检查同义词、字段和证据，再判断原文是否缺失。

先运行 python3 "/skills/weekly-skill/source_pages.py" 论文.pdf pages.json 2 3 --show-lines，换成所需的物理页。复用 pages.json 的 sections。用行号直接提取原句和表值，例如一条笔记含 "section":"论文:p2","lines":[12,15]。跨处取证时写 "evidence":[{"section":"论文:p2","lines":[12,15]},{"section":"论文:p3","lines":[3,5]}]。算术结果用 derived_values 数组标明，并给出 calculation 算式。两项输入都要能在证据行找到，不要用附近的泛泛说明顶替数据。查询 text 是连续短语，可改用标签。确认原文确无答案时才设 allow_empty。
