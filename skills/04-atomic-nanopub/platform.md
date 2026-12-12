# 平台限时执行

先读 `/input/case.json`、`task.md` 和实际附件。确认本次 `case_id`、必须交付的文件、各字段类型以及证据位置。工作文件放 `/app/work`，实际结果和可编辑附件放 `/app/output`。

先给题目要求的每项断言分配一个文件，再写主张、适用条件和最小证据。题目另要退化数值或边界值时，写明该单元格所属的行、列和方法，把原样显示的数字填进该条的 reported_value，在 object 解释数值精度或边界含义。工具从 quote 核对这个数字。题目另问 NA 或空白时记录相应缺测标记。

若题目指定解释显示为零的数值，可把候选表行写成 CSV，首列是行名，每个数据列含原样单元格。用 `python3 SKILL_DIR/find_displayed_zeros.py cells.csv` 定位零是主值还是 ± 后的伴随量。在原页确认行、列和数字，再用这一个单元格构成单独的主张。对显示精度的推断注明由整理者给出。

题目要方向相反的比较时，把原表同一指标的两列及行名保存为 CSV。运行 `python3 SKILL_DIR/compare_cells.py cells.csv 参照列 目标列`。从 positive 和 negative 各选一条，写清该行的实验条件、原值和来源。原表的百分数值带 % 存入 CSV，差值按百分点报告。

需要一条断言对应一个 TriG 时，用 `python3 SKILL_DIR/export_records.py work.json output/A` 一次输出独立文件和 `readback.json`。文件按 claims 顺序编号，读回记录注明每个文件的 claim_id。修改任何断言后用更新后的输入再次执行命令，并在交付清单使用本次生成的读回文件。

开始实质操作后及时保存已核实的结果和 `result.json`。在 900 秒任务中，争取在 600 秒内写出第一版主要交付，保留最后一段时间检查文件和纠正关键错误。已有可靠结果逐步补齐。来不及的部分在规定字段写明范围与具体缺项。

先生成实际文件，再把相对 result.json 所在目录的路径写入 artifacts。核验程序检查已声明文件是否存在。把 `SKILL_DIR` 换成实际目录。题目还要求其他文件时，重复传入 `--artifact`。

```sh
python3 SKILL_DIR/check_output_contract.py /input/case.json /app/output/result.json --artifact actual-output.ext
```

程序通过后，按契约人工核对专业内容、引文和证据位置。参考示例仅用于理解程序输入。
