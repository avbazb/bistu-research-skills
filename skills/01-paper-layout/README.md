# 科研 PDF 文档解析 · 3.1

[官方题面](https://play.bohrium.com/challenge/product-arena-08-3027d350)

检查双栏论文时，文本层常把右栏首句插到左栏中间。先取带坐标的块，再看页面和跨栏接续。表头、脚注和公式保留页内位置，方便回查一个数到底属于哪一列。

将本目录作为一个 Skill 加载，连同材料提出任务，例如“按本技能处理附件，按题目格式交付并核对来源”。执行顺序与异常处理见 SKILL.md。运行脚本需 Python 3.9+，默认使用标准库，附加工具见下。所有规则、脚本和示例随包提供，可在本地副本更新词表、字段和示例后重跑。相对输入路径从调用目录解析。建议运行 python run.py work.json audit.json，由程序保存 UTF-8 输出和执行记录。

工具依赖 PyMuPDF 1.23+（可用时 pip install PyMuPDF），pdf 为路径，pages 为从 1 起的页号，render 为新图片目录。缺库可用 pdftotext -bbox-layout 配合 pdftoppm 或平台读图。demo 用内存生成双栏 PDF。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请按阅读顺序提取示例 PDF，并给出左右栏位置。

示例答复

第 1 页先读通栏标题，再读左栏 Left column，最后读右栏 Right column。两行起点横坐标分别为 40 pt 和 330 pt。逐行坐标见工具输出。

## 配套工具实跑

在本目录运行 python tool.py demo，等效于 python tool.py example.json。正式调用替换为自己的中间记录。以下均为自编示例。新增可选参数和核查步骤见同目录 SKILL.md。

输入

```json
{
  "pdf": ":demo:",
  "pages": [
    1
  ]
}
```

工具输出示例

```json
[
  {
    "page": 1,
    "size": [
      595.0,
      842.0
    ],
    "blocks": [
      {
        "id": "p1b0l0",
        "box": [
          40.0,
          48.17,
          413.55,
          63.29
        ],
        "text": "A study of measurement error across two independent groups of instruments",
        "spans": [
          {
            "text": "A study of measurement error across two independent groups of instruments",
            "size": 11.0,
            "flags": 0,
            "box": [
              40.0,
              48.17499923706055,
              413.5489501953125,
              63.28900146484375
            ]
          }
        ],
        "col": "span"
      },
      {
        "id": "p1b1l1",
        "box": [
          40.0,
          108.18,
          96.86,
          123.29
        ],
        "text": "Left column",
        "spans": [
          {
            "text": "Left column",
            "size": 11.0,
            "flags": 0,
            "box": [
              40.0,
              108.17500305175781,
              96.85899353027344,
              123.28900146484375
            ]
          }
        ],
        "col": "L"
      },
      {
        "id": "p1b1l0",
        "box": [
          330.0,
          108.18,
          394.18,
          123.29
        ],
        "text": "Right column",
        "spans": [
          {
            "text": "Right column",
            "size": 11.0,
            "flags": 0,
            "box": [
              330.0,
              108.17500305175781,
              394.1849670410156,
              123.28900146484375
            ]
          }
        ],
        "col": "R"
      }
    ],
    "regions": [],
    "review": "verify order and nontext against page",
    "images": 0
  }
]
```
