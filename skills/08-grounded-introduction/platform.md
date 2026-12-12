# 平台限时执行

先读 `/input/case.json`、`task.md` 和实际附件。确认本次 `case_id`、必须交付的文件、各字段类型以及证据位置。工作文件放 `/app/work`，实际结果和可编辑附件放 `/app/output`。

先为题目要求使用的每篇文献记一句具体作用，包括参与比较、说明指标或提供设计依据。成稿在对应事实旁附作者和年份，按需补表、图或章节。题目要求 PDF 物理页时，从文件第一页开始计数。正文引用按作者或引文编号识别论文。若有多种方法比较，点明共用的是训练好的模型、数据还是评估协议。文献中方法的作用和本项目已定的实验步骤分别写清。

第一版正文写完后，用 `check_length.py` 同时检查字数和全部指定文献。例如 `python3 SKILL_DIR/check_length.py output/A/answer.md han 1 500 --require AuthorA --require AuthorB`。以题目要求为准改上下限，并把示例名字换成本案各篇引文在正文中的标记。缺项补入对应论述，再重跑。每篇所起的作用从正文就能看到。

开始实质操作后及时保存已核实的结果和 `result.json`。在 900 秒任务中，争取在 600 秒内写出第一版主要交付，保留最后一段时间检查文件和纠正关键错误。已有可靠结果逐步补齐。来不及的部分在规定字段写明范围与具体缺项。

先生成实际文件，再把相对 result.json 所在目录的路径写入 artifacts。核验程序检查已声明文件是否存在。把 `SKILL_DIR` 换成实际目录。题目还要求其他文件时，重复传入 `--artifact`。

```sh
python3 SKILL_DIR/check_output_contract.py /input/case.json /app/output/result.json --artifact actual-output.ext
```

程序通过后，按契约人工核对专业内容、引文和证据位置。参考示例仅用于理解程序输入。
