# 平台限时执行

先读 `/input/case.json`、`task.md` 和实际附件。确认本次 `case_id`、必须交付的文件、各字段类型以及证据位置。工作文件放 `/app/work`，实际结果和可编辑附件放 `/app/output`。

先记录首段开头、末段完整末句和所在页。若指定页在逗号、分号或残句处结束，读下一页到本段末句结束。翻译时随段写原文位置，公式和脚注沿用原页顺序。交付前对照记录的末句，检查译文是否保留条件和结论。

原文出现排序名次、分位数及覆盖保证时，先查接收或入选的比较方向。用同一组能区分升序与降序的分数，各走一次原名次。若计算结果与分位数定义或保证不一致，在校注列出两处原文位置及两种实际结果。译文保留原写法。

校注里需要把显示值代入公式时，将计算结果以原精度写入 JSON。正文若要求保留两位小数，在草稿写 `{{calc:computed:2}}`，再执行 `python3 SKILL_DIR/render_calculations.py work/calculated.json work/draft.md output/A/answer.md`。例中 `computed` 是计算结果的键，可换成实际名称。作者原报值用另一个键和不带小数位参数的标记。核对括号、对数底、单位和指数，再从生成的文件读回两项值。

开始实质操作后及时保存已核实的结果和 `result.json`。在 900 秒任务中，争取在 600 秒内写出第一版主要交付，保留最后一段时间检查文件和纠正关键错误。已有可靠结果逐步补齐。来不及的部分在规定字段写明范围与具体缺项。

先生成实际文件，再把相对 result.json 所在目录的路径写入 artifacts。核验程序检查已声明文件是否存在。把 `SKILL_DIR` 换成实际目录。题目还要求其他文件时，重复传入 `--artifact`。

```sh
python3 SKILL_DIR/check_output_contract.py /input/case.json /app/output/result.json --artifact actual-output.ext
```

程序通过后，按契约人工核对专业内容、引文和证据位置。参考示例仅用于理解程序输入。
