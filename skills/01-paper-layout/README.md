# 科研 PDF 文档解析

[官方题面](https://play.bohrium.com/challenge/product-arena-08-3027d350)

检查双栏论文时，文本层常把右栏首句插到左栏中间。先取带坐标的块，再看页面和跨栏接续。表头、脚注和公式保留页内位置，方便回查一个数到底属于哪一列。

程序根据紧邻表题的通栏表线，将两栏正文和下方表题分开排序。贴近栏缝的短文字如果紧接左栏同一行，也随该行输出。坐标可用于回看每段在原页的位置。

## 开始使用

将整个目录加载为 Skill，按 [操作步骤](SKILL.md) 处理材料。在此目录内执行以下自编示例。示例把结果和执行记录写入当前目录，请为自己的任务另选输出名。

~~~sh
python selftest.py
python run.py example.json audit.json
python make.py recipe.json trial-output
~~~

自测会核对单元格位置、保留小数精度和缺失标记，拒绝错序的网格线。示例数据见 [example.json](example.json)。脚本用 Python 3.12 验证。处理 PDF 时使用 PyMuPDF 1.23 或更新版。可选安装 jsonschema 以核对更完整的本地输出约束。扫描页识别另需 Tesseract 语言数据。相对路径从运行命令的目录解析。

## 输入与输出

工具依赖 PyMuPDF 1.23+（可用时 pip install PyMuPDF），pdf 为路径，pages 为从 1 起的页号，render 为新图片目录。缺库可用 pdftotext -bbox-layout 配合 pdftoppm 或平台读图。demo 用内存生成双栏 PDF。

扫描 PDF 可在输入中加 `"ocr": {"language": "eng", "dpi": 200, "tessdata": "tessdata"}`。`tessdata` 指向含 `eng.traineddata` 的本地目录。若环境可定位语言数据，也可省略目录。中文需对应的语言数据并指定 `chi_sim`，多语页可填 `chi_sim+eng`。OCR 默认处理没有文字层的页。带文字层和扫描图像的页可加入 `ocr.partial_pages`。结果保留未旋转页的坐标，旋转的扫描页按显示方向排序。对最终块文件运行 `python page_summary.py blocks.json`，生成物理页号、旋转、文字来源及各类文字块数量。语言数据由运行环境提供。[PyMuPDF OCR 文档](https://pymupdf.readthedocs.io/en/latest/page.html#Page.get_textpage_ocr) · [Tesseract 语言数据](https://github.com/tesseract-ocr/tessdata_fast)

当表格框只圈住数据区，可在 `regions` 中给 `numeric_columns`，列索引从 0 开始。仅列出应含单个数值的列。`numeric_review` 会指出这些列里无法直接读成数字的文本及行坐标，便于回看原页，原字符串保留。

如果一个单元格把测量值和 `±` 量印在上下两行，先根据正文行与续行的间距设置 `tolerance`，让属于同一数据行的文字进入同一行。再在这个区域设 `cell_line_tolerance`，让单元格内先按上、下行读，同一行从左到右读。两个值的单位都是 pt。首行、中间行和最后一行都对到原页，确认伴随量属于正确的测量值。

设置 `cell_line_tolerance` 后，程序会将只含 `±` 数值的续行附到上一行的对应测量值。`continuation_y` 保留续行的位置。也可单独设 `"join_uncertainty_rows": true` 启用此处理，或传 `false` 保留原行。回读表头时把单位、上下标和脚注标记也查一遍。

将同一张表在各页的区域分别写进 `regions`，为每段指定列间坐标 `cuts`。将下面的 `table_groups` 加入同一份输入。示例中第 4 页和第 5 页重印同一两行表头，第 6 页直接续数据。程序会去掉续页中与首段完全相同的表头，即使该段按无表头传入。数据行保留物理页码、区域 ID 和纵向位置。列数或预期表头对不上时，合并项会记录具体原因，原页的 `regions` 仍可逐段读取。用阅读器显示方向填写旋转表格的 `box` 和 `cuts` 时，在该区域加 `"coordinates":"display"`。该区的 `rows.y` 采用显示方向，`source_box` 保存换算到未旋转页的坐标。坐标单位都是 pt。

合并表的各页区域还会列出框上方和下方的相邻文字 `edge_context`，用于发现漏圈的数据行或混入的脚注。默认查看各 48 pt，可在区域中用同名数值修改查看范围。`display_size` 给出旋转后阅读方向的宽、高。若框超出显示页边，可按这两个值回查使用的坐标方向。

```json
{
  "table_groups": [
    {
      "id": "table-2",
      "header_rows": 2,
      "segments": [
        {"page": 4, "region": "table-2-first"},
        {"page": 5, "region": "table-2-cont"},
        {"page": 6, "region": "table-2-tail", "header_rows": 0}
      ]
    }
  ]
}
```

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请按阅读顺序提取示例 PDF，并给出左右栏位置。

示例答复

第 1 页先读通栏标题，再读左栏 Left column，最后读右栏 Right column。两行起点横坐标分别为 40 pt 和 330 pt。逐行坐标见工具输出。

## 复核实际交付文件

要对单个表格按行列提取，先定位表格范围和每一列的横向边界。用 cells.py 导出 CSV 与带坐标的单元格，空格和原文的缺测符号分别保留。

示例中的 /skills/weekly-skill 请换成当前 Skill 的目录。[逐项复查引文和成品](proof.md)。

正文数据行列数固定时优先用 python3 "/skills/weekly-skill/cells.py" paper.pdf 2 --data-rows 首行唯一词 末行唯一词 --columns 6 --group-size 2 --out grid。列数按印刷列计。每行三组“名称、值”会同时导出原行列和长表 long.csv。没有重复列组时省略 --group-size。该模式适合同行单元格，首列可包含多个词，其他列各占一个词。表头、单位和题注从原页补入。跨栏或缺失单元格导致边界不明时改用手动框。

手动划分时先运行 python3 "/skills/weekly-skill/cells.py" paper.pdf 2 --words 读取第 2 页词框。再用 python3 "/skills/weekly-skill/cells.py" paper.pdf 2 --x 40 150 210 --y 70 90 110 --out grid。这里演示两行两列，横纵坐标含最外边界，要换成实际数据。检查 cells.json 的 check_boundary，跨列标题和跨行脚注要按原版合并归属。
