# 平台限时执行

先读 `/input/case.json`、`task.md` 和实际附件。确认本次 `case_id`、必须交付的文件、各字段类型以及证据位置。工作文件放 `/app/work`，实际结果和可编辑附件放 `/app/output`。

同一次运行有多案时，先为各案完成可编译正文及核心图表或公式。每案首次成功编译就登记已有产物；三案齐备后再细查字重、换行和版面。有些来源能在一次调用中读表、题注和相邻说明，直接将这些证据一起用于正文。

当契约在 `cases` 里列出案例 ID，可在构建时加 `--case-contract /input/case.json`。例如工程在 `output/A` 且 `--pdf-output output/A/main.pdf`，构建成功后会在 `output/result.json` 登记 A 的源码及 PDF。按原页检查无误后，运行 `python3 SKILL_DIR/record_case.py /input/case.json output/result.json A A/main.tex A/main.pdf A/README.md --status completed`，补齐本案实际文件和 `--evidence`。题目使用其他契约结构时按其字段记录。

题目要求计算算例时，先打开含原式的页，按实际分数线、括号和指数范围抄出各项。保存输入和表达式，再生成中间量和最终值。可将算例写成 JSON 对象，例如 `{"observed":"19","total":"30","ratio":"observed / total"}`。进入交付工程，用 `python3 SKILL_DIR/tex_calculation.py values.json calculation.tex --bundle` 生成数值命令和本地生成器。在工程里用 `\input{calculation.tex}` 载入，通过 `\TexCalculationExact{ratio}` 和 `\TexCalculationDecimal{ratio}` 显示结果。变量可引用前面定义的值。若有其他运算可用 Python 标准库或已有生成器。结果表可以使用 `tex_results.py`。按 README 在交付目录实跑重算命令 `python3 tex_calculation.py values.json calculation.tex`，重编后核对各中间值和最终值。

读到入口和依赖就开始第一次编译。完成最后一次源码修改后，用 `build.py 工程/main.tex pdflatex 新构建目录 --pdf-output 工程/main.pdf` 在新目录编译，并将该次成品写入交付路径。检查 `build-review.json` 里的源码提示与版面警告。项目采用自己的编译命令时，用 `tool.py` 核查最终日志、`tex` 文件和 `pdf_check` 中指定的实际 PDF。重点核对表格最右列，以及含百分号、单位或数学符号的整句有没有印全。

多个工程都叫 `main.tex` 时，在各自工程目录运行编译命令，只传本目录的文件名。TeX 会把 `main.pdf` 写进命令的当前目录。用 `build.py --pdf-output` 编译时，保留 PDF 旁的构建回执；在 `pdf_check` 中填 `path` 和 `entry` 可同时核对交付 PDF 与主文件的指纹。最后逐份读交付路径中的 PDF 标题和一条关键表值，再登记完成。

复排算法时，列出参与判定的量及其原文定义。遇到“使用上式定义的分数”之类引用，打开所指原页，把实际定义式排入成品，给它加本地标签，再让算法指向该标签。重编后查定义式、变量与算法中的引用是否都在 PDF 内。

同一编号的公式只放一个 `\label`，所有 `\eqref` 都指向它。保留原出版编号时使用 `\tag`；它和已有 `\label` 可放在同一个公式中。编译日志出现 `Multiple \label` 时，检查同一编号内的所有标签，保留实际引用的一个再重编。

用 `thebibliography` 时保留它生成的书目标题，不再手写一遍。使用 `hyperref` 的技术附录可用 `hidelinks` 保留链接并去掉可见边框。查看编译出的整页，尤其是公式引用和书目标题。

开始实质操作后及时保存已核实的结果和 `result.json`。在 900 秒任务中，争取在 600 秒内写出第一版主要交付，保留最后一段时间检查文件和纠正关键错误。已有可靠结果逐步补齐。来不及的部分在规定字段写明范围与具体缺项。

先生成实际文件，再把相对 result.json 所在目录的路径写入 artifacts。核验程序检查已声明文件是否存在。把 `SKILL_DIR` 换成实际目录。题目还要求其他文件时，重复传入 `--artifact`。

```sh
python3 SKILL_DIR/check_output_contract.py /input/case.json /app/output/result.json --artifact actual-output.ext
```

程序通过后，按契约人工核对专业内容、引文和证据位置。参考示例仅用于理解程序输入。
