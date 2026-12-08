# 文献总结与结构化笔记 · 3.1

[官方题面](https://play.bohrium.com/challenge/product-arena-06-6d8cf72b/guide)

保留论文自己的章节顺序，每条笔记把发现、条件、原因和出处放在一起。可以按主题检索，也能查出哪些章节被漏掉、哪些摘录在原文找不到。

将本目录作为一个 Skill 加载，连同材料提出任务，例如“按本技能处理附件，按题目格式交付并核对来源”。执行顺序与异常处理见 SKILL.md。运行脚本需 Python 3.9+，默认使用标准库，附加工具见下。所有规则、脚本和示例随包提供，可在本地副本更新词表、字段和示例后重跑。相对输入路径从调用目录解析。建议运行 python run.py work.json audit.json，由程序保存 UTF-8 输出和执行记录。

sections 为带 id、text 的章节数组。notes 每项给 id、section、kind、claim、conditions、location、quote、tags。query 可检索全部字段。outline 保留输入顺序，uncovered 列出尚无笔记的章节。

PDF任务可先生成sources.json，再复制为work.json。在work.json中保留原来的sections，添加自己的notes数组与query字符串，然后把work.json传给run.py。文件名可以替换，前后命令使用同一路径即可。query按字面子串匹配；自然语言问题先提取对应的术语或标签，再用返回的笔记回答整个问题。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请把示例结果整理成一条可检索笔记。

示例答复

问题为传感器 A 在什么条件下测得多大的平均误差。记录为 20 °C、3 mm，出处为 D1 第 2 页表 1 的 A 行，检索词为“误差”。

## 配套工具实跑

在本目录运行 python tool.py demo，等效于 python tool.py example.json。正式调用替换为自己的中间记录。以下均为自编示例。新增可选参数和核查步骤见同目录 SKILL.md。

输入

```json
{
  "sections": [
    {
      "id": "results",
      "text": "At 20 °C, sensor A had a mean error of 3 mm."
    }
  ],
  "notes": [
    {
      "id": "n1",
      "section": "results",
      "kind": "measurement",
      "claim": "A 的平均误差为 3 mm",
      "conditions": "20 °C",
      "location": "D1 p.2 Table 1 row A",
      "quote": "At 20 °C, sensor A had a mean error of 3 mm.",
      "tags": [
        "误差"
      ]
    }
  ],
  "query": "误差"
}
```

工具输出示例

```json
{
  "notes": {
    "n1": {
      "id": "n1",
      "section": "results",
      "kind": "measurement",
      "claim": "A 的平均误差为 3 mm",
      "conditions": "20 °C",
      "location": "D1 p.2 Table 1 row A",
      "quote": "At 20 °C, sensor A had a mean error of 3 mm.",
      "tags": [
        "误差"
      ],
      "match": "exact"
    }
  },
  "outline": {
    "results": [
      "n1"
    ]
  },
  "uncovered": [],
  "tags": {
    "误差": [
      "n1"
    ]
  },
  "review": [],
  "hits": [
    {
      "id": "n1",
      "section": "results",
      "kind": "measurement",
      "claim": "A 的平均误差为 3 mm",
      "conditions": "20 °C",
      "location": "D1 p.2 Table 1 row A",
      "quote": "At 20 °C, sensor A had a mean error of 3 mm.",
      "tags": [
        "误差"
      ],
      "match": "exact"
    }
  ]
}
```

## 字段补充

kind 表示内容类型，例如 measurement、method、theory、interpretation。证据来自谁另用 origin 字符串，取作者报告、引述他人、读者推断、独立复算之一。工具会保留附加字段。层级可用章节路径如 4/4.1 作为 section ID；outline 只按该 ID 关联笔记。
