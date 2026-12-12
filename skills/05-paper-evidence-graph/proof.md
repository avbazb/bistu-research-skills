# 从成品回查来源

在工作目录新建 links.json。下例假设成品 draft.md 含有“差值为 2 mm”，输入 field.txt 含有“test 7 mm”和“control 5 mm”。一条记录对应一个能独立核对的结论。

~~~json
[{"id":"d1","target":{"file":"draft.md","quote":"差值为 2 mm"},"sources":[{"file":"field.txt","quote":"test 7 mm"},{"file":"field.txt","quote":"control 5 mm"}],"note":"试验组减对照组，7 − 5 = 2 mm"}]
~~~

在相同目录执行 python3 "$S/proof.py" links.json --out audit.json。PDF 片段加 page 字段，使用从 1 开始的物理页号。若短引多次出现，加 "lines":[起行,末行] 限定范围。行号用 proof.py 文件 --find '关键词' 查询。PDF 增加 --page 页号。可用 PyMuPDF 读取原页坐标，也可用 pdftotext 提取行文。

结果记录文件 SHA-256、引文与行号。未找到或匹配多处的记录列在 issues，命令返回非零值。先对照原页再改，不要仅为了匹配删去限定条件。程序核对片段是否出现。语义、分母和推理方向需要回读判断。扫描页可先识别再核对原图。
