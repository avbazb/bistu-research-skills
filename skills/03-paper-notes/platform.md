# 平台限时执行

先读 `/input/case.json`、`task.md` 和实际附件。确认本次 `case_id`、必须交付的文件、各字段类型以及证据位置。工作文件放 `/app/work`，实际结果和可编辑附件放 `/app/output`。

先按问题找到证据页。对 PDF 用 `python3 SKILL_DIR/source_pages.py papers/paper.pdf sources.json 页码 --find "关键原词"` 看匹配行和上下文，多个词可重复传入 `--find`，要看整页则用 `--show-lines`。`sections` 中为每个证据页填 `id`、`pdf`、`page`，在笔记的 `evidence` 中填对应 `section` 和 `lines: [首行, 末行]`，让程序直接摘录原文。表格行列关系再看原页。`pdf` 用相对工作目录的路径，便于原地重跑。任务要求检索时，把问题对应的筛选条件写入 `queries`，用交付文件实际执行并保存命中出处。

每案的正文和笔记写好就执行查询，再开始下一篇。任务要求每问单独交记录，且契约在 `cases` 中列出案例 ID 时，可在同一次命令中保存查询并登记成果：

```sh
python3 SKILL_DIR/run.py output/A/notes.json output/A/search-results.json --summary --split-queries output/A --case-contract /input/case.json --answer output/A/answer.md
```

把示例里的契约路径和案例目录换为本次的实际路径。程序一次读取论文，逐条执行查询并写 `query-01.json` 等文件，同时把已生成的文件和命中出处登记到 `output/result.json`。按终端输出核对命中的 ID 和页码。新增或改动笔记后，重跑同一条命令更新查询与回执。其他契约结构按题目填写，运行查询可省去 `--case-contract` 和 `--answer`。在 900 秒任务中，先交齐主产物，再做额外复查。

先生成实际文件，再把相对 result.json 所在目录的路径写入 artifacts。核验程序检查已声明文件是否存在。把 `SKILL_DIR` 换成实际目录。题目还要求其他文件时，重复传入 `--artifact`。

```sh
python3 SKILL_DIR/check_output_contract.py /input/case.json /app/output/result.json --artifact actual-output.ext
```

程序通过后，按契约人工核对专业内容、引文和证据位置。参考示例仅用于理解程序输入。
