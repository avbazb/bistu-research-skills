按原文章节顺序记下问题、研究对象、做法、结果和限制。每项写明前提、定位和原文短引。用户要比较时，给每条笔记填写相同名称和类型的筛选字段。向最终文件实际发问，确认每个答案都能返回支持它的笔记和原文。用 tool.py 核对引文与检索结果。

比较宽表的列时不要从连续抽取的数字串数第几项。将 --columns 的输出按行名核对，逐列重算并注明方向。比较表值时把完整列路径作为检索条件，包括方向、层级、数据划分与大小写设置等真实存在的差别。先查看表注规定了哪些行参加汇总，再按这一范围重算。结果要保留参与计算的原值、被排除项及依据，特别留意同名反向关系。

需要按表格比较时，先运行 python3 "/skills/weekly-skill/table_view.py" 论文.pdf 页号。可接多个物理页号。命令把小数值按横坐标对应到表头，并列出不同表中重复出现的对象。使用 --columns 列名1 列名2 只看目标列。--out grid.json 可保存数值和词框。自动匹配适合单行表头、连续小数列，缺测符号、分组表头、复杂合并和跨栏要回查原表。

先确认列名和数据集，再跨表找同一对象在两种条件下的行。实验条件可能写在下一页的表格讨论里。把每个对象的改变前、改变后和有单位的变化量放在一起，避免用同一个条件下不同对象之间的差回答效果问题。

命令中 /skills/weekly-skill 指平台上的 Skill 目录。在自己的项目里换成 SKILL.md 所在的实际目录。示例文件和参数按本次材料替换。

先运行 python3 "/skills/weekly-skill/source_pages.py" 论文.pdf pages.json 2 3 --show-lines，换成所需的物理页。复用 pages.json 的 sections。用行号直接提取原句和表值，例如一条笔记含 "section":"论文:p2","lines":[12,15]。跨处取证时写 "evidence":[{"section":"论文:p2","lines":[12,15]},{"section":"论文:p3","lines":[3,5]}]。算术结果用 derived_values 数组标明，并给出 calculation 算式。两项输入都要能在证据行找到，不要用附近的泛泛说明顶替数据。查询 text 是连续短语，可改用标签。确认原文确无答案时才设 allow_empty。

需要脱离工作目录检索时，运行 python3 "/skills/weekly-skill/notebook.py" notes.json bundle。按 example.json 准备 sections 和 notes。额外在 queries 中为每个问题给 id、text 或 where 筛选条件。交付目录里的 query.py 可直接复查。

answers.json 是程序输出，保留完整查询结果。想精简显示时另外写摘要。修改输入笔记后在交付目录运行 python3 query.py --write 重新生成。进入 bundle 执行 python3 query.py --check 比对保存的结果，或用 python3 query.py --text 关键词 查新问题。没有命中时检查同义词、字段和证据，再判断原文是否缺失。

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
