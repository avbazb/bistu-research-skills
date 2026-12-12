---
name: paper-notes
description: "按原文章节制作可检索论文笔记、问题答案和图表证据索引。"
---

# 文献总结与结构化笔记

读完任务和附件清单后先选提问方式。若要比较多项指标在两个设置间的变化，直接运行下面的 compare.py，它一次生成全部笔记、脚本和查询答案。若要查一组对象的极差、最大值或最小值，按[分组统计](statistics.md)操作。若问题以解释为主，或要从文段、公式、重复编号中取证，用第二节。

## 由原文两行生成比较笔记

~~~sh
python3 /skills/weekly-skill/compare.py --show /input/paper.pdf 3 5
python3 /skills/weekly-skill/compare.py /app/work/job.json /app/output
~~~

把示例中的文件名和物理页换成实际值。先执行第一条，从输出中选取两行。程序列出数值条件只改变一项的候选。先按题目给定的固定条件选 same，再看 change 是否符合题意。读题注和行名确认其余条件。把对应的 quotes 放入下面的配置，连续的原文片段允许跨行。若要比较的两行同时改变多个设置，直接选原文两行，并在解释中写清各项变化。

每问写一项。前两个片段依次是旧设置、新设置的原始读数，末尾有几项结果就填几个 metrics。斜线并列的两个读数各占一项。只把数值型结果作为指标，带单位或后缀的样本数、时长、档位等条件放入 conditions。程序生成各项的前值、后值和差值。claim 只需写解释。用第三个片段补充统计口径或版本表头。纯解释题省略 metrics。文件保存为 /app/work/job.json 后执行第二条命令。

~~~json
{"file":"/input/paper.pdf","items":[{"id":"q1","conditions":"同一相机和光照，改变曝光时间","location":"第3页 Table 2","claim":"两项指标的变化方向不同。","evidence":[{"page":3,"quotes":["short 91.2 84.0","long 92.4 83.1","Both exposures use the same camera."]}],"metrics":[["准确率","个百分点"],["召回率","个百分点"]]}]}
~~~

在输出目录执行 python3 query.py --check。核对 answers.json 的每一问，写出 result.json。若有片段无法定位，直接从 --show 的结果中复制连续原文，保留符号、斜线和版本号。

## 从原文直接取证

先运行第一条命令，确认实际物理页和逐页编号。把文件名换成实际文件名，页码可省略。再写 job.json，运行第二条命令。原始页由程序载入，job.json 只写 notes 和 queries。

~~~sh
python3 /skills/weekly-skill/source_pages.py /input/paper.pdf /app/work/pages.json 2 3 --show-lines
python3 /skills/weekly-skill/notebook.py /app/work/job.json /app/output --pages /app/work/pages.json
~~~

~~~json
{"notes":[{"id":"n1","section":"paper:p2","kind":"表格","location":"物理页 2 表 3","conditions":"室温下的测试","claim":"处理后吸水率从 8.26% 降至 6.31%，下降 1.95 个百分点。","derived_values":["1.95"],"calculation":"8.26 − 6.31 = 1.95","facets":{"topic":"absorption"},"evidence":[{"find":["Table 3","Untreated","8.26"]},{"find":["Treated","6.31"]}]}],"queries":[{"id":"q1","where":{"topic":"absorption"}}]}
~~~

section 使用上一步返回的页编号。find 按顺序填写原文中短而有辨识度的片段，程序从原始页提取唯一命中的完整行、起止位置和中间内容。跨页时为下一项 evidence 单独写 section。同一编号出现在两张表里时，分别引用表号和行名，单独存两项观测。若提示多处命中，补充列名或相邻读数。若没有命中，按页输出查看真实次序，或用同一输出的连续行号 {"lines":[4,9]}。计算值写清操作数、顺序和单位。每问用简短的 facets 标记和 where 精确检索，按命中内容写 result.json。

程序生成 notes.json、answers.json、query.py 及其依赖，按 case.json 列出真实文件。其他材料和自定义格式见 [advanced.md](advanced.md)，安装方法见 [README.md](README.md)。
