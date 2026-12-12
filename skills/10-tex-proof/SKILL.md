---
name: tex-proof
description: "维护可编辑 LaTeX 工程，定位错误、核对引用和图表，独立编译并检查最终 PDF。"
---

# LaTeX 写作与编译

先读任务、模板和交付目录。区分所引论文的作者和当前稿件的署名。根据论文新写简报时，原文作者、机构和发表信息放在来源说明或参考文献中。除非提供本稿署名，新稿用 \author{}，保留原稿署名只适用于原稿修订或原样复排。要求注明来源作者时，在正文中点名该作者并引用文献。

## 把一张来源表写成新的英文双栏短文

先用 python3 /skills/weekly-skill/locate.py /input/paper.pdf 查表号所在物理页。看该页表头、表注、印刷页码和正文。原文表号是文献定位信息，本稿表号由 LaTeX 排版时分配。只给本稿的真实表格用 \caption 后的 \label。原文表号写成固定文字并引用该文献。读者应能看出 “本稿表 1 复排了原文表 5”。有两个来源表时各自标明出处。

## 重编后读数和结论一起更新

比较两组百分数的变化时，直接在 article.json 的 paragraphs 使用 [[pair:名称]] 输出前值、后值和带符号的差值，[[use:名称]] 可在结尾单独复用差值。不要在括号或结尾手填已经引用过的读数。下例把两种方法分别与各自的参照比较。每个 delta 的第二格减第一格。把下面字段合入实际配置，替换行列编号与组名。

~~~json
{"readings":{"A":"[[delta:1.1.2,1.2.2]]","B":"[[delta:1.3.2,1.4.2]]"},"labels":{"A":"Method A","B":"Method B"},"paragraphs":["Error for A changed from [[pair:A]]. For B it changed from [[pair:B]].","The signed changes were [[use:A]] and [[use:B]] percentage points, respectively. [[rank:lower|A|B]]"]}
~~~

[[rank:lower|A|B]] 自动写一句英文比较结论。错误率越低越好，变化更小的组表现更有利，例如 −3 比 −2 更有利。准确率越高越好，改用 higher。两组相同则报持平。rank 比较变化量，不能从中推断显著性或跨任务效果。两个组是不同实验条件时，按原表明确写出各自的条件。重编时直接改 main.tex 开头的原始值即可。只有单组比较时省略 rank。

当正文、结论或表注反复使用同一个读数或差值时，在 article.json 的 readings 中给它取名。每次提及都用这个名字，包括末句。示例中的两次引用会生成同一个可重算的差值。实际表格、署名和来源按下文配置。

~~~json
{"readings":{"dayChange":"[[delta:1.1.2,1.2.2]]"},"paragraphs":["The signed change was [[use:dayChange]] percentage points."],"notes":"Daytime change, revised minus original: [[use:dayChange]] percentage points."}
~~~

用 source_table 直接取原表时，可以将上面的值换成 [[read:Original|Revised|Day]]。正文和表注都支持 [[use:dayChange]]。不同条件碰巧数值相同时仍要分别命名。用有符号差值时，把相减顺序写清楚。若读者会改数据，结尾也应使用引用，原表中的常数和研究条件保留原值。

先运行 python3 /skills/weekly-skill/table_view.py /input/paper.pdf 3，3 换成原表的物理页号。如果输出中有需要的行名和完整列名，用下面的 source_table 直接生成整行。要求完整复排一行、只分析几个条件时，表格仍保留该行的所有列。把需要讨论的列写在 paragraphs 中。只在明确要求截取指定列时才给 source_table 添加 columns。

~~~json
{"title":"Error by Test Condition","attribution":"J. Chen et al.","original_table":"2","pdf_page":3,"source_table":{"file":"/input/paper.pdf","index":1,"rows":["Original","Revised"],"stub":"Method"},"caption":"Error (%) by condition.","scope":"the complete Original and Revised rows","paragraphs":["In daylight, the error was [[read:Original|Day]]% for the original system and [[read:Revised|Day]]% for the revised system. The signed change was [[read:Original|Revised|Day]] percentage points."],"reference":"Replace with the source reference."}
~~~

把配置存为 /app/work/article.json，执行 python3 /skills/weekly-skill/article.py /app/work/article.json。index、行名和列名从 table_view.py 的输出复制。两段名称取原值，三段名称用第二行减第一行，最后一段始终是列名。article-cells.json 保留各单元格原页坐标。成品 main.tex 只需 LaTeX 即可重编。若自动识别缺列、表头多层或有合并关系，先读原页，再用以下手填方案。

普通英文双栏 article、一张有数据行和分组表头的结果表，优先用下面的命令同时生成可编辑 main.tex、编译记录、依赖和 PDF。只写一次原文表号，程序在正文和题注引用同一出处。先写 /app/work/article.json，全部用英文普通文本，数值按原精度写成字符串，表内百分号和 & 不用转义。spans 每项依次给跨几列和显示文字，组名为空则省略分组行。可省略 spans、printed_page 和 notes。scope 用英文写明选取了哪几行或列。署名、来源和实际数据按材料替换。

~~~json
{"title":"Accuracy at Two Temperatures","attribution":"J. Chen et al.","original_table":"4","pdf_page":6,"printed_page":42,"caption":"Validation accuracy by temperature.","scope":"the validation results","headers":["Setting","Day","Night"],"spans":[[1,""],[2,"Accuracy (%)"]],"groups":[{"name":"Test A","rows":[["Warm","94.00","88.40"],["Cold","92.10","89.20"]]}],"notes":"Both rows use the same test split.","paragraphs":["Daytime accuracy changed from [[cell:1.1.2]]% to [[cell:1.2.2]]%. The signed change was [[delta:1.1.2,1.2.2]] percentage points."],"reference":"J. Chen et al. Illustrative example. Replace this citation."}
~~~

**把正文读数直接连到表格。** 比较原始读数时，优先把下列引用写在 paragraphs 的英文句子里。每个编号都从 1 开始，依次表示第几组、本组第几条数据行、从左数第几列。行名也占一列，表头和组标题不占数据行。单元格中填普通十进制数，单位留在表头和正文。

- [[cell:1.1.2]] 取第一组第一行第二列，保留原小数位。
- [[delta:1.1.2,1.2.2]] 用后一格减前一格，保留正负号。准确率和错误率以百分数给出时，差值单位为 percentage points。分数相减用 points。数值可能为负时用 signed change was，避免写成下降负数。

生成的 main.tex 在文件开头用 \SetStudyValue 集中保存这些读数，改一个数再编译，表格、引用它的正文和差值一起更新。核对原文的印刷读数时仍用原始数值。试改数据只在独立副本中做。[可运行例子](linked.json)

~~~sh
python3 /skills/weekly-skill/article.py /app/work/article.json
~~~

正文写出指定配置各自的操作、同时变化的条件和比较方向。每换指标就明确是准确率、错误率还是分值。只在表注定义的行列范围内重算统计量。读回 PDF 和构建记录，按 case.json 列实际交付文件。需要公式或特殊版式时，可继续编辑 /app/work/article-draft/main.tex，再用 brief.py 构建这个文件。改过源文件后保留修改稿。

## 继续修改已生成的文章

article.py 已经调用 brief.py。完成时，project/BUILD-RECORD.md 给出复编方法、编译引擎、依赖和本次编译记录，build-transcript.txt 存原始输出。直接使用这些文件。先看 project/main.pdf 和实际日志。版面与内容符合任务时，下一步只更新上层 result.json 的正文、状态、证据和文件清单。要修订文件中的文字时，只改 main.tex，再执行一次下面的命令。程序从已交付的源文件重新编译，在工作区保留上次成品和本次日志，交付工程只带本次的编译记录。

~~~sh
python3 /skills/weekly-skill/brief.py /app/output/project/main.tex
~~~

## 自写 LaTeX 或继续修改源文件

普通英文双栏短文的源文件放在 /app/work/draft/main.tex，用下面的命令直接完成编译、装配工程、记录依赖和生成逐页预览。可编辑源文件和成品默认在 /app/output/project。题目另定目录时加 --target 绝对路径。最后打开 PDF、按 case.json 填好 result.json，artifacts 按相对路径写 project/main.tex、project/main.pdf 和实际构建记录。

~~~sh
python3 /skills/weekly-skill/brief.py /app/work/draft/main.tex
~~~

脚本在标准双栏简报中自动平衡跨栏表下方的正文，把落在文末的单独一行平衡命令提前到正文起点。若要保持原版浮动位置，加 --keep-float。

**只有一张跨栏宽表的英文短文**，使用标准 twocolumn article，紧接 \begin{document} 写 \maketitle，在 main.tex 内直接写完整的 table*，运行上面的 brief.py 命令即可。程序在构建副本中将宽表放入标题下方，紧接着恢复双栏正文，不用强制分页。适合单页可容纳的表。若指定保留浮动位置，加 --keep-float。原模板指定字体、多张宽表、跨页长表或自定义文类则走下方常规构建。先按原题说明比较哪两条实验配置，若段落中切换了参照行，要重新写明该比较对象。避免把另一对实验中改变的条件写到当前差值上。

读任务、交付格式和已有工程。保留原模板的文类、字体、引用样式和必填项。已有工程报错时先按[工程与编译](advanced.md)定位首个根因。要从 PDF 或 CSV 制表时，先生成可编辑的表，再写解释。

~~~sh
python3 /skills/weekly-skill/material.py /input/paper.pdf 3 --tables --save /app/work/job.json
python3 /skills/weekly-skill/make.py /app/work/job.json /app/work/build
~~~

两条命令之间打开 job.json，只保留目标表，核对每个表项的 columns、label 和行范围。第一个数据行编号为 1。CSV 可以从以下示例开始，第一列为行名。路径相对配置文件。

~~~json
{"tables":[{"id":"exp","file":"readings.txt","take":["Error"],"label":"Method","caption":"Error (%)","groups":[["Room temperature",1]],"notes":["Lower values indicate fewer errors."]}],"title":"Calibration example","paragraphs":["See [[table:1]]."]}
~~~

take 按交付顺序选择数据列。groups 给上层标题和各自跨列数。相同名字在不同分组出现时，先给 columns 取唯一名字，再用 headers 给出展示名，如 {"early loss":"Loss","late loss":"Loss"}。长表头可写成 "Training\naccuracy"。sections 用 {"1":"Control","6":"Treatment"} 在相应行前插入组名。notes 每条写一条表注。重复的行名按组保留。转录依据随 transcription.json 保存。

draft 下的 table-1.tex 等文件可直接用 \input{table-1} 插入模板，表内引用标签是 tab:t1 等。新写双栏英文稿时填写 title 和 paragraphs，程序自动生成 main.tex 并把 [[table:1]] 转成表号引用。补齐来源、实验条件、表注中术语的原义和必要计算。涉及次数、阈值或排除条件，先用变量写出不等式，再翻译为没有多重否定的句子，明确等于阈值的对象去向。

表格在目标字体下测量实际宽度。先调整列间距，仍放不下时自动跨栏，再长就让行名换行。wide 为 true 指定跨栏，为 false 限定单栏。若表头或数据本身过宽，在 headers 里按语义断行或将不同指标分成两张共享行名的表。保留数据精度。先据原表核对方向和单位，再看编译后的可见行列、页边和文中引用。

常规英文稿在修订后仍用开头的 brief.py 出包，按日志打开实际页面。正文里引用表格使用自动编号。若表格排到了单独一页而正文还有空间，优先考虑把普通双栏文章中唯一一张宽表与标题放在一起。多张表按引用先后安放，正文不要手工插入强制分页符。

## 指定模板与工程修订

按[现有工程的构建命令](custom-build.md)生成独立副本，保留文类、署名和字体。依赖、示例和使用范围见[说明](README.md)。
