# LaTeX 写作与编译

运行 python article.py linked.json --target demo/project 可编译自编示例。建议把 linked.json 复制到工作目录，脚本用同级目录保存草稿。改动 demo/project/main.tex 的一个 SetStudyValue 定义后，直接用 pdflatex 编译两次即可重算正文差值。例子用 xfp 和 booktabs，双栏均衡另用 balance。

[官方题面](https://play.bohrium.com/challenge/product-arena-07-865de7e4/guide)

把源码修复、编译、看成品和解压重编分开做。先找真正引发后续报错的位置，再核对缺字、引用和图表。尤其检查新图是否真的出现在最终 PDF 里。

## 开始使用

将整个目录加载为 Skill，按 [操作步骤](SKILL.md) 处理材料。在此目录内执行以下自编示例。示例把结果和执行记录写入当前目录，请为自己的任务另选输出名。

~~~sh
python selftest.py
python run.py example.json audit.json
python make.py recipe.json trial-output
~~~

自测会检查首个编译错误、未解析引用、缺字、裸百分号和简单数据表的差值与跨列标题。示例数据见 [example.json](example.json)。脚本用 Python 3.12 验证。处理 PDF 时使用 PyMuPDF 1.23 或更新版。可选安装 jsonschema 以核对更完整的本地输出约束。重编工程需要 latexmk、对应的 TeX 引擎、模板、字体和宏包。运行自测无需安装 TeX。相对路径从运行命令的目录解析。

## 输入与输出

tool.py 输入 log 路径或 text 日志串，输出首错和问题行上下文。可传 tex 源文件路径和 pdf_check 必须在成品中找到的短句，用来查找裸百分号、单个 `equation` 中的多重标签、截断及缺项。可选 python build.py 工程/main.tex xelatex 全新目录，支持 pdflatex、xelatex、lualatex，需相应 TeX 发行版和 latexmk。主文件在子目录时，可用 `--project-root` 指定工程根目录。新目录的 build-review.json 记录源码检查及版面问题。编译成功后检查实际 PDF。

编排派生表格与正文算例时，可以使用 [计算结果生成说明](references/computed-table.md) 和 tex_results.py 共享数值。正文引用同一个行键和指标键，修改输入后由计算脚本重写表格和算例。

单独的数值算例可把输入和公式按顺序写入 JSON，例如 `{"count":"19","total":"30","rate":"count/total"}`。在工程目录执行 `python SKILL_DIR/tex_calculation.py values.json calculation.tex --bundle`，同时生成数值和工程内的计算器。在主文件用 `\input{calculation.tex}`，通过 `\TexCalculationExact{rate}` 或 `\TexCalculationDecimal{rate}` 取得分数或小数。支持四则运算、括号和 min、max、abs。收到工程后可在其目录运行 `python tex_calculation.py values.json calculation.tex` 重算。

复排有文字层的表格时，可用 `python table_spans.py 原文.pdf 物理页号` 打印单元格位置、文字、字体及字重。按需加 `--box 左 上 右 下`，坐标采用 PDF 点。使用 `build.py` 复编最终源码时，可附加 `--pdf-output 工程/main.pdf` 将新 PDF 直接写入交付位置。

表格正文是按行对齐的文字层时，用 `--row-range "第一行的行名" "最后一行的行名" --latex-columns 列数` 导出数据行。列数包含行名列，两个标签各要定位到一行。标签重复时加 `--box 左 上 右 下` 缩小区域，也可单用 `--box` 框出表内数据。列间没有贯通的空隙时，改传 `--latex-rows 列间坐标1 列间坐标2 …`。坐标以未旋转的页面为准，单位为 pt。命令保留文字层的加粗和空单元格，转义百分号等字符。把输出放到 `tabular` 中已排好的表头下面。

`--pdf-output` 在 PDF 旁写入回执，记录这次编译的主 `.tex` 文件和 PDF 指纹。将 `pdf_check.path` 指向交付 PDF，再在同一个对象中填 `entry` 指向主 `.tex`，即可核对两个文件与回执的一致性。工程可以移动，使用移动后两份文件的路径即可。

需要确认某句实际印出来时，在构建命令中加 `--require-text "该句的可提取正文"`，每句可传一次。成功时回执记录这些句子。缺句时，先读构建报告定位内容，修正后再更新交付 PDF 和回执。

多案可运行 `python build_suite.py build-plan.json 新构建目录`。编译清单为 JSON 数组，每项填写主文件 `entry`、编译器 `engine`，可选 `required_text` 短句数组。目录中的 `build-results.json` 逐案列出成品、退出码和日志位置。需随编译更新案件清单时加 `--case-contract case.json`。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请定位示例日志中的首要错误并给修复顺序。

示例答复

先查 main.tex 第 14 行的 badmacro 命令是否拼错、是否缺少定义或宏包。修正后重新编译，再看第 20 至 21 行是否仍超出版心。

## 检查实际PDF的输入示例

将pdf-check.example.json复制到工作目录作为work.json，把log和path改成本次日志与PDF的路径；pages填写实际要求的页数，required填写应出现在PDF文字层中的内容。在工作目录运行：

```text
python "SKILL_DIR/run.py" work.json audit.json
```

SKILL_DIR替换为本资源目录。图像中的文字和公式仍按SKILL.md的步骤看页图核对。

## 复核实际交付文件

编译命令要求 latexmk 和选定的 TeX 引擎。脚本读取最后一次日志，发现未解析引用和缺字时保留诊断，修好再交付。--allow-warnings 仅用于保留草稿，回执中仍列问题。

S 为当前 Skill 目录。[逐项复查引文和成品](proof.md)。

编译在系统临时目录进行，结束时完整日志写入命令指定的构建目录。临时目录需要足够空间容纳一份工程。回执中的页数与各页尺寸取自实际 PDF，尺寸单位为 pt。

对需要单案交付清单的任务，--case-contract 仅在字段兼容且文件尚不存在时写出初步结果，保留实际的构建回执位置。核对最终 PDF 和来源后按任务要求填完清单。
