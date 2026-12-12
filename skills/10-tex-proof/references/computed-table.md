# 把计算结果写入 LaTeX

同一行、同一指标只在计算脚本里确定一次。把 `tex_results.py` 放到计算脚本旁，生成与稿件同目录的 `results.tex`。下面的数字是自编例子。

```python
from pathlib import Path
from tex_results import render

columns = [
    {"key": "initial_m", "heading": "Initial (m)", "format": ".2f"},
    {"key": "final_m", "heading": "Final (m)", "format": ".2f"},
    {"key": "change_m", "heading": "Change (m)", "format": ".2f"},
    {"key": "relative_percent", "format": ".1f", "show": False},
]
rows = []
for site, start, end in [("A", 2.7, 3.24), ("B", 4.0, 3.1)]:
    rows.append({
        "id": site,
        "label": site,
        "values": {
            "initial_m": start,
            "final_m": end,
            "change_m": end - start,
            "relative_percent": 100 * (end - start) / start,
        },
    })
Path("results.tex").write_text(render(columns, rows, "Site"), encoding="utf8")
```

键区分测量值、原文报告值和复算值。能进表的列由生成器按同一列顺序写表头和数据。`show: False` 的量供正文或算例引用。格式限定为 `.0f` 到 `.12f` 等十进制格式，`g` 按有效数字，`e` 用科学记数法。行键和列键由字母开头，只用英文字母、数字和下划线。

```tex
\input{results.tex}
\begin{tabular}{lrrr}
\hline
\TexProofHeader
\hline
\TexProofRows
\hline
\end{tabular}

Site A changed by \TexProofValue{A}{change_m}\,m
(\TexProofValue{A}{relative_percent}\% of its initial value).
```

先运行计算脚本，再编译。调整一个输入并重建时，检查表格与正文同时更新。交付前抽查原文数据、列名和本轮结果。生成程序保留数据与版面的一致性，原文取值和计算定义仍需核对。
