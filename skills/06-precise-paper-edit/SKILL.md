---
name: precise-paper-edit
description: "中英文学术逐句校对、重大歧义审查、局部替换和可选择采纳的改稿。"
---

# 学术语言润色

先读任务和原稿。要润色表格中的逐任务比较，先取出研究者自己做的两行。原稿可能用错了指标，按原表保留每项任务。比如四项任务中三项报告准确率、另一项报告误差，改写时保留四项，给误差单独写单位和方向。

~~~sh
python3 /skills/weekly-skill/table_view.py /input/paper.pdf 3 --arms "First" "Second" --out /app/work/rows.json
~~~

把 3 换成物理页，First 和 Second 换成原文行名。若命中，按原表从左到右读完输出的 endpoints，为每项补入 metric、unit，并与题注一起按下方示例交给 make.py。输出为空时，从页面逐列读取两行，留意带版本号、斜线或跨列的表头。对每项写明两种做法、两次读数和变化量。若用户只要求指定的几列，按要求选列。参考文献给出的结果与论文作者自己的结果分开写。

原文中的数据集名、任务代号和版本后缀按原样写，直接说明这个任务测量什么。只有来源明确给出全称或定义时才展开缩写。需要查术语时使用下方命令。若检索结果只有表头，正文采用原标识和指标名。

~~~sh
python3 /skills/weekly-skill/table_view.py /input/paper.pdf --terms "任务代号" "单位缩写"
~~~

按任务中的数量词列出需要写进正文的对象，逐一对应原文的组名、处理、读数和单位。多个任务时把每项的处理前后读数、方向和差值写在同一句里。统计方法写明对什么量、按哪些重复观测汇总。原稿只写两组而任务要求三组时，查研究设计和表格中是否还有同条件的未处理组或共同参照。只有材料支持时才补入。若存在多个合理候选，在修改记录里列出选择依据或仍缺的信息。

任务多要求一组、原稿只点名部分组时，先运行这一条。把末尾的两个编号换成原稿在表中对应的编号，命令会取出同列的其他组，并单列多处出现的名称。编号和值左右相邻时适用。原始输入不在当前目录时用实际路径。

~~~sh
python3 /skills/weekly-skill/table_view.py /input/paper.pdf --peers A2 B2 --out /app/work/columns.json
~~~

先读输出中 study_design 的原文片段，找到论文如何给实验对象分组。遇到多个分组维度，沿用原稿点名的对象和比较条件。例如原稿比较同一材料的两种处理，任务希望说明三组差异，论文又明确指定空白对照，就把空白对照和两种处理写成三组。保留相同的材料、测量时间与剂量。换成三种材料各比较一次会引入六组对象，改变原稿的比较问题。若材料仍有两种解读，在修改记录说明另一个解释及理由。

若两处有共同参照，核对设计、单位与组别定义，再把参照、处理一、处理二的条件和结果全部写进正文。参照是依研究设计推定时，直接写“以文中未处理的某组为参照”，在修改理由中说明选择依据。条件不止一种可能时，把有实据的候选和各自数值交给作者选择。相同编号也可能来自不同条件，保留各自出处。对照命令输出的 column 序号，在下方 series 的相应对象中加 "column_file":"columns.json"，将某一组的 value 换成 "column":1，程序按组名、列序号载入原值与坐标。每一个组名后紧跟处理和读数，科学计数法的倍数随各自读数写全。

**三组及以上共用同一指标**时，把每组的设置和读数放进 groups。differences 给出实际需要比较的组，按 to 减 from 求差。relative 为 true 时另算相对变化，分母是 from 组。每组的原句和物理页写入该组的 support。这样读者能区分没有处理的参照、不同处理之间的差值和相对变化率。

~~~json
{"series":[{"id":"test","fixed":"各组样品取自同批材料","metric":"吸水率","unit":"%","groups":[{"name":"甲组","condition":"未处理","value":"12.0"},{"name":"乙组","condition":"常温处理","value":"11.0"},{"name":"丙组","condition":"低温处理","value":"9.9"}],"differences":[{"from":"乙组","to":"丙组","relative":true}],"support":[{"location":"表 2","quote":"替换为原表三组数据及条件"}]}],"edits":[{"id":"s","original":"改进了1.1%。","parts":[{"pair":"test"}],"reason":"补齐组别，区分百分点和相对变化率。"}]}
~~~

用 python3 /skills/weekly-skill/make.py /app/work/job.json /app/output 生成 clean.md 和 changes.json。正文保留本次实验能够支持的结论。对原稿的批评、旧说法和另需确认的事项写入 changes.json。

遇到一张表同时列出外部结果和作者自己的多个实验，先按提问选要比较的两行。若只问作者两种实现，正文只写这两行及其差值。外部结果的身份和误用原因写进 changes.json。跨表比较时，读完下一页接续的讨论，先交代前后两组各自做了什么，再给数据。

多个任务的指标或单位不同，采用 endpoints。每行都带指标名、数值、单位和前后方向，程序按对应单位自动计算差值。比例本身用 %，两个比例相减用百分点。标成 0 到 100 分的评分指标用分。统计范围只覆盖原文确实汇总的读数。把下面示例的实验名、统计方法、整行数据和出处换成真实材料，中文结果与逐项理由一次生成。

~~~json
{"series":[{"id":"ab","fixed":"研究人员在同一批样本上比较两种工艺","arms":["工艺甲","工艺乙"],"statistic":"三次测量的中位数","endpoints":[{"name":"零件甲","metric":"合格率","unit":"%","before":"91.20","after":"92.05","better":"higher"},{"name":"零件乙","metric":"外观评分","unit":"分","before":"84.0","after":"83.6","better":"higher"}],"support":[{"location":"表 2 题注和两行原值","quote":"逐字替换为原文证据"}]}],"edits":[{"id":"s1","original":"工艺乙在每一项上都更好。","parts":[{"pair":"ab"}],"reason":"分别列出两项指标的变化，保留下降的一项。"}]}
~~~

~~~sh
python3 /skills/weekly-skill/make.py /app/work/job.json /app/output
~~~

## 指标和单位相同的多个对象

逐项比较两种处理时，读完题注和跨页接续的讨论，再写出哪组用了哪种处理。表号只作定位。把两组实际做法写进 arms，固定条件写成完整句放在 fixed。每行按组名顺序填入同一个对象的两项读数。工具用十进制数计算后者减前者，分别描述上升、下降或持平。用同一个名字指同一个对象，异名留在修改记录。材料只给训练占比时就写占比。相同比例下还可能分到不同样本。

~~~json
{"series":[{"id":"change","fixed":"两种工艺使用同批材料，均在室温下检测","arms":["常规工艺","新工艺"],"metric":"合格率","unit":"%","better":"higher","show_direction":true,"contrast":true,"rows":[["甲组","91.20","94.30"],["乙组","92.05","93.85"]],"support":[{"id":"实验记录","location":"表 2 和第 4 页工艺说明","quote":"常规工艺和新工艺在室温下检测同批材料"}]}],"edits":[{"id":"s1","original":"工艺改善约为 3%。","parts":[{"pair":"change"}],"reason":"指明两种工艺及各组的绝对变化。"}]}
~~~
~~~sh
python3 /skills/weekly-skill/make.py /app/work/job.json /app/output
~~~

在 support 里为读数和条件分别保留原句、原表和物理页。允许多组 series。better 取 higher 时以新值减旧值，取 lower 时以旧值减新值，得到的改善量为正表示变好，为零表示持平。state_direction 为 true 时补充各对象的变化方向。contrast 只用于比较同一指标下两个对象的改善幅度。若一次改变多个因素，把全部变化写清。保持原稿中均值、中位数、最好成绩等统计口径。原稿误读和未提供的材料另记，正文直接写实测结果。要定制句式可用 lead，保留 {{fixed}}、{{from}}、{{to}} 和 {{metric}}。

## 从原表选取单元格

从两组原始读数生成改写，保留原句、依据、改动位置和可选择的定稿。

读任务和输出格式。把每个比较写成一对坐标 [表区 id,行号或完整行名,列名]。before 与 after 对应 from 和 to。fixed 写不变条件，metric 写共同指标，better 选 lower 或 higher。共享项可放进 common。程序用原表小数计算后值减前值。百分数之差用百分点。建议在 template 里按上下文写句子，用 {{name}}、{{before}}、{{after}}、{{change}} 替换网络名、带单位的两项读数和带方向的变化量。{{delta}} 为差值的绝对值。不要让模板替你判断因果。 若要比较两项改善的幅度，顶层加 contrasts，例如 [{"id":"gap","pairs":["a","b"]}]，再用 {"pair":"gap"} 插入胜出对象及差值。只比较同一指标、同一条件下的两项非负改善。edits 的 parts 按顺序穿插作者文字和比较句，accept 列出采用的修改编号，省略时采用全部。已有手改稿用 current 传入 [{“id”:“s”,“text”:“…”}]，与原句冲突时保留手改。先读 clean.md 比较每个对象的实际变化，再写总结。纯文字润色见 advanced.md。

处理 PDF 时先运行下方第一条命令找表区，最后一个参数是物理页。选定行后写一份任务配置。采用 CSV 时跳过第一步。示例中第一列是行名。

~~~sh
python3 "/skills/weekly-skill/material.py" /input/paper.pdf 3
python3 "/skills/weekly-skill/make.py" /app/work/job.json /app/output
~~~

PDF 写法是在示例表项中把 file 换成实际 PDF 路径，再加 page、clip 和 columns。比如 "page":3,"clip":[30,80,560,220],"columns":["误差","样本量"]。clip 用左、上、右、下四个 PDF 点坐标，只框数据行。columns 按原页从左到右写完整数据列名。take 只填需要的列。数据行须在同一水平线上。含文本或空格列时用 boundaries 指定行名和各列的全部横向分界线。labels 可按顺序另给易读行名，会保留原页行文。第一个数据行的编号是 1。

可直接改写下面的自编示例。路径相对 job.json，平台附件建议用 /input 下的完整文件名。独立项目中把 /skills/weekly-skill 替换为本目录。

~~~json
{"tables":[{"id":"exp","file":"readings.txt","scope":"室温，独立测试集，误差越低越好","unit":"%","take":["误差"]}],"pairs":[{"id":"m","name":"试验组","before":["exp",1,"误差"],"after":["exp",2,"误差"],"fixed":"相同室温和测试集","metric":"误差","better":"lower","from":"常规工艺","to":"改进工艺"}],"edits":[{"id":"s","original":"效果好了约 1%。","reason":"明确选择的工艺及误差的绝对变化。","parts":[{"pair":"m"}]}]}
~~~

先打开产物核对内容。平台案件需要 result.json 时按实际 case_id、交付路径和证据填写。附件只作为研究材料。未包含在本次任务中的示例文件无需交付。

[其他材料、复杂任务与自定义格式](advanced.md) · [输入示例](recipe.json) · [依赖与复用](README.md)
