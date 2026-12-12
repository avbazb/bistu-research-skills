# 平台限时执行

先读 `/input/case.json`、`task.md` 和实际附件。确认本次 `case_id`、必须交付的文件、各字段类型以及证据位置。工作文件放 `/app/work`，实际结果和可编辑附件放 `/app/output`。

先查会改变结论或操作的术语、数字和条件，在依据中写下核实后的说法。原稿给出相对比较的参照对象、各组分母或排序名次时，先用 SKILL.md 对应的计算命令得到结果，再写清稿。成稿只采用核实后的值和条件，按逐项依据回查有没有带入原稿中已经纠正的说法。

稿件同时给出排序阈值与覆盖保证时，先查分数定义。选一个试用阈值，依据原规则核验阈值两侧各一个分数是否入选。用 `--rule-example` 传入阈值、入选分数和落选分数。清稿草稿用 `{{calc:source_check.manuscript_text_zh}}`，依据草稿用 `{{calc:source_check.evidence_text_zh}}`，一次计算填入两处。依据补原文页码、公式和覆盖条件。下面的例子用阈值 2.5，入选分数为 2，落选分数为 3。

```sh
python3 SKILL_DIR/check_order_statistic.py auto 1 2 3 4 --minimum-coverage 0.8 --printed-order descending --rule-example 2.5 2 3 \
  --render work-draft.md output/C/answer.md --render work-notes.md output/C/rationale.md
```

原文名次公式为 `ceil((n+1)×目标覆盖率)` 时用 auto，其他公式传入实际名次。核对生成的清稿只保留读者实际执行的排序。印刷原文与执行规则的差异列在修改依据中。

开始实质操作后及时保存已核实的结果和 `result.json`。在 900 秒任务中，争取在 600 秒内写出第一版主要交付，保留最后一段时间检查文件和纠正关键错误。已有可靠结果逐步补齐。来不及的部分在规定字段写明范围与具体缺项。

先生成实际文件，再把相对 result.json 所在目录的路径写入 artifacts。核验程序检查已声明文件是否存在。把 `SKILL_DIR` 换成实际目录。题目还要求其他文件时，重复传入 `--artifact`。

```sh
python3 SKILL_DIR/check_output_contract.py /input/case.json /app/output/result.json --artifact actual-output.ext
```

程序通过后，按契约人工核对专业内容、引文和证据位置。参考示例仅用于理解程序输入。
