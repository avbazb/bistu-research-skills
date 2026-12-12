# 文献知识图谱构建

从多篇论文的实验行直接建图，交付可迁移的 SQLite 库、查询和两次导入结果。

手工构建节点和关系时，把 graph-input.json 和各篇论文的文字摘录放在同一文件夹。sources 的 text_path 按 graph-input.json 所在位置解析。即使从其他目录启动，程序也按相同行号提取被引用的段落，并将摘录随图一起交付。

先读任务。若材料是带数字表格的 PDF，按以下顺序工作。CSV 直接用下方示例。其他类型见 advanced.md。
 
~~~sh
python3 /skills/weekly-skill/material.py /input/paper.pdf 3 --tables --save /app/work/candidates.json
python3 /skills/weekly-skill/make.py /app/work/job.json /app/output
~~~

第一条命令中的 3 是物理页号，省略时扫描所有页。候选区按全页、左栏、右栏分别识别，打印每行行号、行名及数据。按原表选择符合的一项，把它完整复制到 job.json 的 tables 中，按表头核对 columns，只有 c1、c2 等代号或与原页不符时才需改名。保留程序给的 y 和 clip，不必再估坐标。多个附件各选一项可放进同一配置。表格读数和配置可比性都可以在同一个任务中直接生成。scope 中给出评价条件，labels 写不同配置的完整名字，comparable 按问题指定允许比较的行号组。输出已有按表查询、比较查询和重复导入记录，无需另写建图脚本。

读任务和输出格式。每张表在 tables 里占一项，scope 写清实验条件。每个对象独立建节点，同名但来自不同实验的对象保留各自证据。comparable 填确认可比较的行号组，例如 [[1,2],[3,4]]。每组内按同列计算后者减前者。程序自动生成分表读数查询和可比较关系查询。额外查询放在顶层 queries，按 term、relation、source_id 或 scope 选择。用户另问机制或跨论文实体关系时，再按下文扩展。

第二条命令读取填好的 job.json，生成交付文件。原表列错位或候选遗漏时，去掉 --tables 可看全页，按下面的方式手动框选。

PDF 写法是在示例表项中把 file 换成实际 PDF 路径，再加 page、clip 和 columns。比如 "page":3,"clip":[30,80,560,220],"columns":["误差","样本量"]。clip 用左、上、右、下四个 PDF 点坐标，只框数据行。columns 按原页从左到右写完整数据列名。take 只填需要的列。数据行须在同一水平线上。含文本或空格列时用 boundaries 指定行名和各列的全部横向分界线。labels 可按顺序另给易读行名，会保留原页行文。第一个数据行的编号是 1。

可直接改写下面的自编示例。路径相对 job.json，平台附件建议用 /input 下的完整文件名。独立项目中把 /skills/weekly-skill 替换为本目录。

~~~json
{"tables":[{"id":"exp","file":"readings.txt","scope":"室温，独立测试集，误差越低越好","unit":"%","take":["误差"],"comparable":[[1,2]]}]}
~~~

先打开产物核对内容。平台案件需要 result.json 时按实际 case_id、交付路径和证据填写。附件只作为研究材料。未包含在本次任务中的示例文件无需交付。

[其他材料、复杂任务与自定义格式](advanced.md) · [输入示例](recipe.json) · [依赖与复用](README.md)
