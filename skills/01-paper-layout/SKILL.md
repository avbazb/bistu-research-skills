---
name: paper-layout
description: "提取科研 PDF 正文、双栏顺序、表格、公式和页内坐标，适用于扫描页与混合版式复核。"
---

# 科研 PDF 文档解析

先读任务与输出字段。要求解析某张表或某张图所在的一页时，直接用原题注编号定位，例如 "Table 2" 或 "Fig. 4"。同页的几个标题用英文逗号分隔。已知物理页时直接把编号字符串替换为页码。命令末尾可按顺序给出每张表的 CSV 文件名。

~~~sh
python3 /skills/weekly-skill/page.py /input/paper.pdf "Table 2" /app/work/page table.csv
~~~

该命令在 /app/work/page/draft 生成正文、图注、数据和坐标。按原稿抄录时保留作者原有的用词、语法、拼写和符号。即使确信原文有笔误，也把更正建议写进答复。确认源文区域、断词和表格无误后，直接复制所需文件到交付目录，避免重新打字。发现漏段、栏序或表格范围问题时按以下方式修订。

打开 draft/body.txt、draft/structure.json 和各张 CSV。照原页检查栏序、表头和图注。程序按字号和位置分开两栏，通栏段落将页面分成上下两段。左栏如果承接上页，先保留句尾，再到右栏开始新节。正文只取原页文字，分析和版面说明写入答复。原始行和坐标随提取结果保存在结构文件中。

编辑 /app/work/page/job.json。frames 的顺序就是读序，用四个 PDF 点坐标圈住正文，跨图表时分成多个框。legends 单列图注。逐一设置表项的 csv 文件名，删去不需要的表。核对 line_wraps 中的断词，必要时在对应页写 "joins":{"exam-ple":"example"}。生成最终文件后再按 case.json 填 result.json。

~~~sh
python3 /skills/weekly-skill/make.py /app/work/page/job.json /app/output
~~~

程序优先识别带题注、列名清楚的数值表。表题独占一行、扫描页、图内说明、跨行单元格和含公式的表格可能要人工圈选。只需表格、候选有误或需要合并续表时，按下面步骤补选。

读任务和输出格式。数字表格先运行第一条命令。它会给出候选表区的 JSON 和逐行预览。核对原页，选用候选项里的 y、clip、columns 和 label。columns 只列数据列，label 是行名表头。表号写 table，原题注写 caption，输出文件名写 csv。第二条命令同时导出 CSV 和逐格坐标，含逗号的行名会自动加引号。不要手抄 CSV，避免算法名里的逗号挤乱整行。多页续表共用一个 csv，表头只写一次。

正文和图注放在同一任务配置的 pages 数组里，按下例选择矩形，正文按 frames 的顺序拼接，图注独立保存。将示例坐标换成本页真实边界，跨栏图表周围的正文分成多个矩形。

~~~json
{"pages":[{"file":"/input/paper.pdf","page":3,"frames":[[42,170,289,732],[311,170,551,380]],"legends":{"Fig. 2":[310,570,560,629]}}]}
~~~

structure.json 保存逐数据格坐标和读序，body.txt 保存正文。断词参考文中其他拼写，line_wraps 记录处理结果，特殊拼法用页内 joins 指明。公式、扫描件和特殊表头见 advanced.md。

~~~sh
python3 /skills/weekly-skill/material.py /input/paper.pdf 3 --tables
python3 /skills/weekly-skill/make.py /app/work/job.json /app/output
~~~

手工选表区时，page 是物理页，clip 是左、上、右、下四个 PDF 点坐标，y 是数据行中心的纵坐标范围。文本列可用 boundaries 指定行名和数据列的全部横向分界线。首个数据行编号为 1。CSV 示例以首列作为行名。

可直接改写下面的自编示例。路径相对 job.json，平台附件建议用 /input 下的完整文件名。独立项目中把 /skills/weekly-skill 替换为本目录。

~~~json
{"tables":[{"id":"exp","file":"readings.txt","scope":"室温，独立测试集，误差越低越好","unit":"%","take":["误差"],"table":"表 1","caption":"室温下的误差","csv":"data.csv","label":"方法"}]}
~~~

先打开产物核对内容。平台案件需要 result.json 时按实际 case_id、交付路径和证据填写。附件只作为研究材料。未包含在本次任务中的示例文件无需交付。

[其他材料、复杂任务与自定义格式](advanced.md) · [输入示例](recipe.json) · [依赖与复用](README.md)
