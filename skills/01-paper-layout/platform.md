# 平台限时执行

先读 `/input/case.json`、`task.md` 和实际附件。确认本次 `case_id`、必须交付的文件、各字段类型以及证据位置。工作文件放 `/app/work`，实际结果和可编辑附件放 `/app/output`。

先生成所需页的正文、坐标和表格候选。直接核对原页中的跨栏、读序和表格首末列。对有原生文字但表格为图像的页，在主解析配置的 `ocr.partial_pages` 填入物理页码。题目指定正文块文件时，直接以它作为 `run.py` 的输出。补做混合页 OCR 后，用更新后的主配置覆盖重建这个指定文件。若题目要说明页来源，对最终块文件执行 `python3 SKILL_DIR/page_summary.py output/blocks.json`，使用程序输出的页来源、旋转和块数。再补人工核对的表格或读序说明。

遇到跨页表格时，先确认页间的表号、表头和列位置。将各页框选区域按顺序写进 `table_groups`，用一次解析生成合并表。对于内容实际横排的旋转页，可按页面显示坐标圈表，设 `coordinates` 为 `display`。交付前看各页区域的 `edge_context`，用框外文字确认首尾行和表注位置，再回查分页接缝。需要交配置文件时，直接在 `output` 目录保存配置，用它生成正式结果。调用格式见 README.md。

表内出现上下排列的测量值与伴随量时，按原页间距设置数据行的 `tolerance` 与单元格内部的 `cell_line_tolerance`。若结果中的一行只有 `±` 数值，可在该区域加 `join_uncertainty_rows: true`，把伴随量附回上一行对应单元格。先对照可见原值校核一整行，再查每页表头中的单位和分页接缝。

任务若要求按 `documents` 交多份 PDF 的 `blocks` 和 `text_artifact`，先用 `python3 SKILL_DIR/export_documents.py manifest.json output/result.json` 一次生成全套。清单写 `case_id` 和 `documents`，每项给 `id`、`pdf` 及所需的 `pages` 或 `ocr`。程序给出的框已经是未旋转 PDF 坐标，即使屏幕里页面旋转了也原样使用。题目要求去除页眉或页码时，把核实的原块 ID 填入该文档的 `exclude_blocks` 数组再运行导出。保留其他行的框和文本，不做整页重排。最后用同一命令加 `--verify` 回查丢掉的正文或偏离原文字块的坐标。

开始实质操作后及时保存已核实的结果和 `result.json`。在 900 秒任务中，争取在 600 秒内写出第一版主要交付，保留最后一段时间检查文件和纠正关键错误。已有可靠结果逐步补齐。来不及的部分在规定字段写明范围与具体缺项。

先生成实际文件，再把相对 result.json 所在目录的路径写入 artifacts。核验程序检查已声明文件是否存在。把 `SKILL_DIR` 换成实际目录。题目还要求其他文件时，重复传入 `--artifact`。

```sh
python3 SKILL_DIR/check_output_contract.py /input/case.json /app/output/result.json --artifact actual-output.ext
```

程序通过后，按契约人工核对专业内容、引文和证据位置。参考示例仅用于理解程序输入。
