# 平台限时执行

先读 `/input/case.json`、`task.md` 和实际附件。确认本次 `case_id`、必须交付的文件、各字段类型以及证据位置。工作文件放 `/app/work`，实际结果和可编辑附件放 `/app/output`。

先用输入目录和运行标识把命令、配置、日志和结果连起来。先写实跑设置和可复核的方法正文，只重算任务要求且输入齐全的关键量。

原文给出排序、入选条件和覆盖保证时，用 `check_order_statistic.py --minimum-coverage` 核对名次与保证。覆盖率给的是分数时保留分数，如 `--minimum-coverage 5/6`。若名次公式是 `ceil((n+1)×目标覆盖率)`，名次参数用 auto。只有一个方向通过时，程序的 `cutoff_operation` 给出排序方向、名次、阈值和比较方式。按定义或证明核实后，把该对象直接写进配置，并用 `render_calculations.py` 把同一组值填进方法正文。论文中的冲突写法及其计算结果留在核查记录。按折比较时，候选分数与校准分数都由同一折对应的模型给出。

开始实质操作后及时保存已核实的结果和 `result.json`。在 900 秒任务中，争取在 600 秒内写出第一版主要交付，保留最后一段时间检查文件和纠正关键错误。已有可靠结果逐步补齐。来不及的部分在规定字段写明范围与具体缺项。

先生成实际文件，再把相对 result.json 所在目录的路径写入 artifacts。核验程序检查已声明文件是否存在。把 `SKILL_DIR` 换成实际目录。题目还要求其他文件时，重复传入 `--artifact`。

```sh
python3 SKILL_DIR/check_output_contract.py /input/case.json /app/output/result.json --artifact actual-output.ext
```

程序通过后，按契约人工核对专业内容、引文和证据位置。参考示例仅用于理解程序输入。
