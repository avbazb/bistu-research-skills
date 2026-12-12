---
name: atomic-nanopub
description: "把论文结论拆成带证据的原子断言，导出结构化记录及 Nanopublication TriG 命名图。"
---

# 微型出版物

从论文表格直接发布每一条观测和派生结果，保留两项操作数。

先读任务。若材料是带数字表格的 PDF，按以下顺序工作。CSV 直接用下方示例。其他类型见 advanced.md。
 
~~~sh
python3 /skills/weekly-skill/material.py /input/paper.pdf 3 --tables --save /app/work/candidates.json
python3 /skills/weekly-skill/make.py /app/work/job.json /app/output
~~~

第一条命令中的 3 是物理页号，省略时扫描所有页。候选区按全页、左栏、右栏分别识别，打印每行行号、行名及数据。按原表选择符合的一项，把它完整复制到 job.json 的 tables 中，按表头核对 columns，只有 c1、c2 等代号或与原页不符时才需改名。保留程序给的 y 和 clip，不必再估坐标。多个附件各选一项可放进同一配置。scope 中写清任务，参数规模会留在原行引文里。若给每行设置 labels，scope 也会保留原行名。

读任务和输出格式。每个入选单元格生成一条观察，pairs 中的每对行按列再生成一条推导。sources 的 id 默认对应附件文件名，作者与版本取自论文首页。creator 是本次整理者。operation 选 reduction 算前值减后值，选 change 算后值减前值。只选口径一致的行。缺失值和文本型结论走下文手工记录流程。

第二条命令读取填好的 job.json，生成交付文件。原表列错位或候选遗漏时，去掉 --tables 可看全页，按下面的方式手动框选。

PDF 写法是在示例表项中把 file 换成实际 PDF 路径，再加 page、clip 和 columns。比如 "page":3,"clip":[30,80,560,220],"columns":["误差","样本量"]。clip 用左、上、右、下四个 PDF 点坐标，只框数据行。columns 按原页从左到右写完整数据列名。take 只填需要的列。数据行须在同一水平线上。含文本或空格列时用 boundaries 指定行名和各列的全部横向分界线。labels 可按顺序另给易读行名，会保留原页行文。第一个数据行的编号是 1。

可直接改写下面的自编示例。路径相对 job.json，平台附件建议用 /input 下的完整文件名。独立项目中把 /skills/weekly-skill 替换为本目录。

~~~json
{"tables":[{"id":"exp","file":"readings.txt","scope":"室温，独立测试集，误差越低越好","unit":"%","take":["误差"],"pairs":[[1,2]],"operation":"reduction"}],"sources":[{"id":"readings.txt","title":"校准实验示例","authors":["示例作者"],"year":2026,"version":"v1"}],"creator":"示例整理者"}
~~~

先打开产物核对内容。平台案件需要 result.json 时按实际 case_id、交付路径和证据填写。附件只作为研究材料。未包含在本次任务中的示例文件无需交付。

[其他材料、复杂任务与自定义格式](advanced.md) · [输入示例](recipe.json) · [依赖与复用](README.md)
