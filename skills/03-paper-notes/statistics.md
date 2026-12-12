## 分组统计和逐列笔记

一条命令把原表按组写成可检索笔记，并按组复算。

读任务和 case.json。先决定用户要检索什么。PDF 里有数值表格时，第一步直接在工作目录生成可查询的初稿。这样能保留原表的列名、读数和邻近段落，不用手抄整页或猜行号。

~~~sh
python3 /skills/weekly-skill/make.py --start /input/paper.pdf /app/work/notes
~~~

末尾可加物理页码，如 3 4。省略时扫描整篇。程序写出 job.json、带编号的原文 passages.json 和可查询的 draft。对照题注保留正确表区，删去其余候选。选列、选行或求极差用下方分组统计。解释性问题在 passages 数组中直接选取上一步给出的 ref，填入解释、条件和检索键。

~~~json
{"ref":"p3b7","claim":"填原文支持的解释","conditions":"给出成立的前提","facets":{"topic":"method"}}
~~~

为每问写一项 queries，例如 [{"id":"q1","where":{"column":"Error"}},{"id":"q2","where":{"topic":"method"}}]。把配置保存在原目录，执行下列命令直接交付，再依据实际文件写 result.json。若有一条证据对不上，回到原文块或原坐标选取，不要把摘要当成逐字引文。

~~~sh
python3 /skills/weekly-skill/make.py /app/work/notes/job.json /app/output
~~~

读任务和输出格式。要比较多个配置或复跑查询，先选表区。程序按列生成笔记并运行实际查询。group 中的 rows 按原文顺序列出展示行，exclude 只排除不参与运算的行，汇总行不当作观测。stats 可选 range、min、max、delta、mean。basis 写选择依据。按问题定义 queries，where 里可以用 column、group、table 字段。需补入相邻解释时加 passages，每项填写 id、quote、claim、conditions、location。交付目录已含 query.py、notes.json、answers.json，可直接执行 python3 query.py --check。

原表列错位或候选遗漏时可以手动框选。

PDF 写法是在示例表项中把 file 换成实际 PDF 路径，再加 page、clip 和 columns。比如 "page":3,"clip":[30,80,560,220],"columns":["误差","样本量"]。clip 用左、上、右、下四个 PDF 点坐标，只框数据行。columns 按原页从左到右写完整数据列名。take 只填需要的列。数据行须在同一水平线上。含文本或空格列时用 boundaries 指定行名和各列的全部横向分界线。labels 可按顺序另给易读行名，会保留原页行文。第一个数据行的编号是 1。

可直接改写下面的自编示例。路径相对 job.json，平台附件建议用 /input 下的完整文件名。独立项目中把 /skills/weekly-skill 替换为本目录。

~~~json
{"tables":[{"id":"exp","file":"readings.txt","scope":"室温，独立测试集，误差越低越好","unit":"%","take":["误差"],"groups":[{"id":"前后两次","rows":[1,2],"stats":["delta","range"]}]}],"queries":[{"id":"q","where":{"column":"误差"}}]}
~~~

先打开产物核对内容。平台案件需要 result.json 时按实际 case_id、交付路径和证据填写。附件只作为研究材料。未包含在本次任务中的示例文件无需交付。

[其他材料、复杂任务与自定义格式](advanced.md) · [输入示例](recipe.json) · [依赖与复用](README.md)

