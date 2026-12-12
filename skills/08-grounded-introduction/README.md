# 引言与相关工作写作

[官方题面](https://play.bohrium.com/challenge/product-arena-04-4b82ad21/guide)

在本目录运行 python compose.py contrast.json draft，即可生成两种处理的结果段与复验方案。draft/intro.md 是正文，draft/sources.json 保存每组的设置、原值、差值和来源。按研究问题组织文献，把不同方法放在相同条件下比较。用最接近的已有研究反查拟写的创新点，删掉材料撑不住的“首次”，然后把证据放在具体论断旁。

## 开始使用

将整个目录加载为 Skill，按 [操作步骤](SKILL.md) 处理材料。在此目录内执行以下自编示例。示例把结果和执行记录写入当前目录，请为自己的任务另选输出名。

~~~sh
python selftest.py
python run.py example.json audit.json
python make.py recipe.json trial-output
~~~

自测会更换原句、移除引用标记，检查清稿与证据是否仍能对应，比较两种数据划分。示例数据见 [example.json](example.json)。脚本用 Python 3.12 验证。处理 PDF 时使用 PyMuPDF 1.23 或更新版。可选安装 jsonschema 以核对更完整的本地输出约束。相对路径从运行命令的目录解析。

## 输入与输出

sources 含 id、text 和可比条件 scope。claims 含 id、kind（prior、comparison、gap 或 own）、text、support 数组，每条支持给 id、quote、location。gap 另给 boundary。coverage 可反查一篇文章支持哪些句子，review 是待复核项。

要直接核对原 PDF，可在来源项填写 pdf 路径，并在相应 support 中给物理页码 page。程序用 PyMuPDF 查该页的实际文本，将找不到引文的页记入 review。

若正文限 180 到 320 汉字，先把要提交的正文保存为 body.md，再运行 `python check_length.py body.md han 180 320`。返回 JSON 中的 count 是实际计数，超出时退出码为 1。附加书目、审查说明前后都不要改变已计数的正文。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请根据示例来源写一句相关工作。

示例答复

已有研究在 20 °C 下测得传感器 A 的平均误差为 3 mm [D1]。若研究问题涉及温度变化，下一句可以提出“温度变化时，测量误差如何变化？”。

## 字段补充

scope 只放在 sources 的每项中，并填写字符串。arms 放在 support 的每项中，是至少两个不同对象名称组成的字符串数组。

## 复核实际交付文件

用 python3 "/skills/weekly-skill/run.py" work.json audit.json 核对。参照 example.json，将 manuscript 指向最终清稿，claims 的 text 填清稿原句。support 中可用 marker 记录引文号，用 conditions 分别列 population、split、metric、budget、protocol。发现引用脱落、清稿改后与映射不符或两项研究的条件不同时，回到原文逐项定范围。

示例中的 /skills/weekly-skill 请换成当前 Skill 的目录。[逐项复查引文和成品](proof.md)。

同一段中出现多项研究时，指代可能跨组就直接写研究者或组名。先把项目计划和有文献依据的发现分开，再核对短引是否真的出自那一页。核验程序返回的候选页只用于找原文。
