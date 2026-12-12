---
name: tex-proof
description: "维护可编辑 LaTeX 工程，定位错误、核对引用和图表，独立编译并检查最终 PDF。"
---

# LaTeX 写作与编译

先看任务和交付要求。修改已有工程或使用指定模板时，保留文类、署名、字体与引用样式，按[工程构建](custom-build.md)编译独立副本。编译失败先修复[第一处根因](advanced.md)。只需生成可插入模板的表格时，用[表格转录与排版](article-guide.md)中的 material.py 和 make.py。

## 从来源表写一篇英文双栏短文

要求更新表格后正文跟着变时，直接用 article.py 从一份数据生成整篇可编辑稿。先生成可编译的版本，再在生成稿上调整特殊格式。整篇只需一次构建命令。

1. 用 python3 /skills/weekly-skill/locate.py /input/paper.pdf 定位表格。打开原页，核对作者、表号、PDF 页序、印刷页码、单位和实验条件。区分来源作者与本稿署名，未指定本稿作者时留空。
2. 打开 [pair-example.json](pair-example.json)，用实际内容替换示例，在 /app/work/article.json 保存一份配置。headers 写列名，groups 里的 rows 依原表顺序填完整数据，每个原始读数只在这里录入一次，用字符串保留小数位，单位放表头。只讨论部分条件时仍保留题目要求复排的所有行列。重复行名按其分组或位置区分。需要跨列表头、从 PDF 自动取行或标注印刷页码时看[完整配置](article-guide.md)。
3. 在 readings 中给每项比较命名。[[delta:1.1.3,1.2.3]] 用后一格减前一格，编号依次是组、组内行、列，均从 1 开始，行名占一列。两行多列的表可以用同一对行，分别选不同列。段落写普通英文，程序自动转义、添加表号、来源和文献引用。
4. 在 paragraphs 中写清每组的比较对象和相减方向。百分率用 “The error rate changed from [[pair:N]].” 同时写出两次读数和有符号的百分点差。末段再次提到差值就用 [[use:N]]。单个读数用 [[cell:1.1.3]]。结尾用高低描述方向时，写 “After adjustment, the rate was [[direction:N]].” 该引用会随原值改为高出、低于多少个百分点或持平。全文包括末句只用引用表达这些差值，不再手填一遍数字。比较两组变化量时单独写一句 [[rank:lower|N|S]]，标签填入 labels。错误率用 lower，准确率用 higher。重编会自动切换优胜组或写明持平。只比较观察值，不从单次读数推出差异具有统计显著性。

~~~sh
python3 /skills/weekly-skill/article.py /app/work/article.json
~~~

检查 /app/output/project/main.pdf 中可见的列、页数、单位和交叉引用。读者可直接修改 main.tex 中的 \SetStudyValue 再编译。要求验证联动时，在副本中改一个读数，核对表、正文和结尾的变化，交付仍用原值。只在需要修改已生成的源文件时，改完后再运行 python3 /skills/weekly-skill/brief.py /app/output/project/main.tex。

project/BUILD-RECORD.md 给出重编命令、依赖和编译记录，build-transcript.txt 保存原始输出。按 case.json 填写 result.json，artifacts 列出相对路径和实际交付的源文件、PDF 与记录。其他示例和适用范围见[说明](README.md)。
