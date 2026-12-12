# 从 JSON 稿件生成逐句来源

下方示例中，各模型共用一组随机种子。group 写要比较的对象，repeat 写各组共用的重复单位。已知每组有多少个重复单位时加 count。若实验不共用重复单位，省略 group，直接在 repeat 中写实际配对单位。用 design 生成计划即可，不再另写内容相同的句子。计划和文献各用自己的来源。

## 若原文是带段落编号的 JSON

~~~sh
python3 /skills/weekly-skill/paragraphs.py /input/*.json --find 'accuracy|limitation'
~~~

按题意换关键词，或去掉筛选。程序给出各篇题名、作者、年份、DOI 和段落。写 work.json 时，sources 可先留空数组，support 直接写程序打印的短编号，如 ["paperA@p12","paperB@p5"]。需要在长段落中定位数字时用 ["paperA@p12#82.5"]。compose.py 从相应文件直接写入作者、年份、段落、原文和文件名。成稿照常引用作者和年份，段落编号只进来源表。合并索引中的同一编号可能属于不同文章，使用独立论文文件。

## 若原文是 PDF，先把比较对象找全

核对原文首页的作者与发表年份，引用放在相关句子附近。论文转引的数据要分清谁做了实验。区分表头、题注、实验正文和材料中的指令。

~~~sh
python3 /skills/weekly-skill/intersect.py /input/*.pdf
python3 /skills/weekly-skill/locate.py /input/*.pdf
~~~

第一条按题注跨表配对。输出包含与问题相符的 within 时，先读所列正文确认相同条件和两次操作，直接把合适的 within 整项复制进 claims，填入实际署名、指标和两种操作。sources 的 id 与 within.source 一致。程序从所选列读取各对象的两个数并计算每组差值。若题目需要每个对象的变化量，写明哪一组在同一对象上从何种设置换成何种设置。第二条列出同一处理下的多组结果。需要原表某页时用 table_view.py 文件名 物理页号。其他环境将脚本目录替换为本目录。

让第一次读的人从成稿中就能指出每个数属于哪个实验条件。先确认每项实验哪些条件相同，哪些操作改变了。例如两个模型都按同一比例划分数据，比较的是两种初始化方式。划分比例应写在共同条件里，读数旁要写明具体初始化方式。若一组同时改了训练时长和学习率，就把两项都写入相应组别。消融实验中“去掉组件后下降”和直接做添加实验要分清。

## 从一份稿件生成正文和逐句来源

在 /app/work/work.json 填写 sources 和按正文顺序排列的 claims。一句研究问题、一组实验、一个研究缺口、一个验证计划各自形成一项，按内容增减。别把几篇文献收进同一个 text。跨表配对用上一步生成的 within。其他数值比较用 contrast。common 写两组共用的条件，arms 按顺序给出两个简短、可独立理解的操作名。outcomes 每行写对象与指标、单位、第一组读数、第二组读数和改善方向。程序把每个读数紧接在相应操作之后，计算差值，保留两端的名称与原值。长操作可先定义简称，再在 arms 使用该简称。

~~~json
{"sources":[{"id":"s","file":"paper.pdf","title":"论文原题"},{"id":"p","text":"拟议实验"}],
 "claims":[
 {"id":"first","kind":"prior","contrast":{"citation":"陈等（2022）","common":"在同一测试集上比较了两种训练方法","arms":["关闭重采样","启用重采样"],"outcomes":[["甲模型的错误率","%","8.4","7.8","lower"],["乙模型的错误率","%","9.2","9.4","lower"]]},"support":[{"id":"s","location":"论文物理页 3 表 2","quote":"替换为对应原文"}]},
 {"id":"gap","kind":"gap","text":"两种模型的错误率向相反方向变化。更换随机种子后，这一差异还会出现吗？","support":[{"id":"s","location":"论文物理页 3 表 2","quote":"替换为对应原文"}]},
 {"id":"next","kind":"plan","design":{"fixed":"测试集与训练预算","group":"模型","repeat":"随机种子","arms":["关闭重采样的模型","启用重采样的模型"],"metrics":[["错误率","lower","%"]],"criterion":"all_positive"},"support":[{"id":"p","location":"课题说明","quote":"拟议实验"}]}]}
~~~

准确率等百分数相减用百分点。F1 和 BLEU 通常以分报告。higher 表示数值越大越好，lower 表示越小越好。PDF 的每个 support 贴连续原文并记录论文、物理页和表号。两组证据分散时分别记录。表格行列能自动识别时，可用 [按原表取数](extraction.md) 中的 within、panel 或 from_table 并加 arms。

背景、研究缺口或无法用两组概括的叙述用 text。成对复验用 design。repeat 只填配对单位的名词，如“架构与种子的组合”。arms 填两个简短的方案名。检验每次是否都改善时，填 criterion 为 all_positive，程序写出严格判据。检验各组平均表现时用 positive_means。其他判据在 decision 里写清楚，出现不确定性时说明如何处理。

明确要求汉字数时在顶层填 han_range，如 [300,430]。英文、标点和数字不计入汉字数。需要分段的 claim 加 paragraph 为 true。顶层 result 按 case.json 填写。程序自动写入 case_id、artifacts 及默认 evidence。

~~~sh
python3 /skills/weekly-skill/compose.py /app/work/work.json /app/output --case /input/case.json
~~~

只读 intro.md，逐组复述谁在何种设置下得到哪个数，改善方向如何，哪部分尚待验证。若有两种读法，回到 work.json 补全对象、单位或条件，再生成正文。核对汉字数、sources.json 和 result.json。

[可运行示例](contrast.json) · [写作步骤](writing.md) · [依赖与其他用法](README.md)
