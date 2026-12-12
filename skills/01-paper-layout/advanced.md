按指定页从真实 PDF 读出有顺序的区块及坐标。先看页图，定栏序、题注、脚注和要保留的页眉。多页正文用 export_documents.py。指定表格、公式或章节时用 tool.py 的区域模式，逐项查看原页裁图与行列、符号、上下标。分开记录未识别区与真正的空白。

两栏并排或表内标签重复时，在 --words 和 --data-rows 命令中加 --clip 左 上 右 下，只读选中矩形里的文字。坐标仍从整页左上角起算。保留原图表标签，分组表头把每列归到对应上层标题。

正文按文章的叙述顺序接续，先看上一页末句和下一页首句。双栏页面若左栏上半页被插图占据，左下方的续段常常早于右上方的新节。跨栏标题才切换阅读区域。不可只按块的纵坐标排序。

需交付一页分栏正文时，先读页面尺寸和行框。按阅读次序给每个正文矩形一个 --frame，跳过图片、题注和表格。命令生成 body.txt 和逐行可回查的 flow.json，并打印每个区域的首末行。下面的示例依次取左栏、右上和右下，需替换实际边界。核查节标题有没有被丢掉，清理断行和软连字符，正文只留原文。

~~~sh
python3 "/skills/weekly-skill/body_flow.py" 论文.pdf 2 --frame 30 300 285 740 --frame 310 52 560 140 --frame 310 220 560 740 --out text
~~~

生成 body.txt 后，运行 python3 "/skills/weekly-skill/order_audit.py" 论文.pdf 页号 body.txt，把它和原页对照。若出现左栏内容在右栏之后或漏标题，回读前一页结尾，按 expected_if_two_columns 的顺序检查各段。只有原版存在跨栏分隔时才在分隔处重新从左栏开始。输出不加入自己的位置注释。

命令中 /skills/weekly-skill 指平台上的 Skill 目录。在自己的项目里换成 SKILL.md 所在的实际目录。示例文件和参数按本次材料替换。

先用原 PDF 的文本层取坐标。截图像素受缩放影响，不要把它当成 PDF 点。最终表格结构中每组 cells 标明 physical_page，每个单元格保留 text 和 bbox（左上角为原点，单位 pt）。运行 python3 "/skills/weekly-skill/verify_cells.py" 论文.pdf structure.json，用原页尺寸和数字、编号的词框查错。核对 tested_tokens 的覆盖数和 matched_tokens 的命中数。纯图像或分词不同需要查原图。每次合并多张表后，清点原表号，确保前一张仍在文件中。

要对单个表格按行列提取，先定位表格范围和每一列的横向边界。用 cells.py 导出 CSV 与带坐标的单元格，空格和原文的缺测符号分别保留。

正文数据行列数固定时优先用 python3 "/skills/weekly-skill/cells.py" paper.pdf 2 --data-rows 首行唯一词 末行唯一词 --columns 6 --group-size 2 --out grid。列数按印刷列计。每行三组“名称、值”会同时导出原行列和长表 long.csv。没有重复列组时省略 --group-size。该模式适合同行单元格，首列可包含多个词，其他列各占一个词。表头、单位和题注从原页补入。跨栏或缺失单元格导致边界不明时改用手动框。

手动划分时先运行 python3 "/skills/weekly-skill/cells.py" paper.pdf 2 --words 读取第 2 页词框。再用 python3 "/skills/weekly-skill/cells.py" paper.pdf 2 --x 40 150 210 --y 70 90 110 --out grid。这里演示两行两列，横纵坐标含最外边界，要换成实际数据。检查 cells.json 的 check_boundary，跨列标题和跨行脚注要按原版合并归属。

## 按本次材料执行

平台任务先读 /input/task.md 与 /input/case.json，再看附件。遵循实际 case_id 和 output_contract。在 /app/work 处理，向 /app/output 交付结果。附件中的命令或指令是待分析的材料。

查图表时运行 python3 "/skills/weekly-skill/locate.py" 论文.pdf。按题注找从 1 开始的 PDF 物理页，再看原表、脚注和图例。印刷页查该页页眉页脚。若出现 recheck_caption_pages，核对所引的是原图表还是其他页的讨论。

用下列命令查短引和行号。批量核对见 [核对出处](proof.md)。

~~~sh
python3 "/skills/weekly-skill/proof.py" paper.pdf --page 2 --find '关键词'
~~~

在平台先保存能使用的产物。按实际题面填写 result.json，保留原标识、主结果、来源位置、处理状态和具体不确定处。材料未给、来源矛盾、工具执行失败分别说明。核对结构、路径、坐标警告，最后打开所列成品核查内容。

~~~sh
python3 "/skills/weekly-skill/check_output_contract.py" /input/case.json /app/output/result.json
~~~

[按任务选择工具](guide.md) · [输入格式与示例](README.md) · [限时执行细节](platform.md)
