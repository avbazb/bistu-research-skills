# 文献知识图谱构建 · 3.0

[官方题面](https://play.bohrium.com/challenge/product-arena-10-760d1a0b/guide)

先解决同名误合并和关系方向，再提供按名称、方向和条件查询的工具。同一缩写有多个含义时保留候选，查询结果带回两端实体及原句。

将本目录作为一个 Skill 加载，连同材料提出任务，例如“按本技能处理附件，按题目格式交付并核对来源”。执行顺序与异常处理见 SKILL.md。运行脚本需 Python 3.9+，默认使用标准库，附加工具见下。所有规则、脚本和示例随包提供，可在本地副本更新词表、字段和示例后重跑。相对输入路径从调用目录解析。建议运行 python run.py work.json audit.json，由程序保存 UTF-8 输出和执行记录。

nodes 使用 id、name、type、location、quote、可选 aliases。edges 使用 id、from、to、relation、scope、polarity、location、quote。query 可给 term（名称或 ID）、direction（in 或 out）、relation、scope、polarity。hits 返回一跳及两端证据，ambiguous 列候选。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请查探头甲测了哪个指标，给出条件和出处。

示例答复

探头甲对应 sensor A。文献报告了它在 20 °C 下的平均误差，数值为 3 mm。沿有向边 e 可回查 D1 第 2 页表 1 的 A 行。

## 配套工具实跑

在本目录运行 python tool.py demo，等效于 python tool.py example.json。正式调用替换为自己的中间记录。以下均为自编示例。新增可选参数和核查步骤见同目录 SKILL.md。

输入

```json
{
  "nodes": [
    {
      "id": "A",
      "name": "sensor A",
      "type": "device",
      "location": "D1 p.2 Table 1 row A",
      "quote": "At 20 °C, sensor A had a mean error of 3 mm.",
      "aliases": [
        "探头甲"
      ]
    },
    {
      "id": "M",
      "name": "mean error",
      "type": "metric",
      "location": "D1 p.2 Table 1 row A",
      "quote": "At 20 °C, sensor A had a mean error of 3 mm.",
      "aliases": [
        "平均误差"
      ]
    }
  ],
  "edges": [
    {
      "id": "e",
      "from": "A",
      "to": "M",
      "relation": "measured",
      "scope": "20 °C",
      "value": "3 mm",
      "polarity": "affirmed",
      "location": "D1 p.2 Table 1 row A",
      "quote": "At 20 °C, sensor A had a mean error of 3 mm."
    }
  ],
  "query": {
    "term": "探头甲",
    "direction": "out"
  }
}
```

工具输出示例

```json
{
  "nodes": {
    "A": {
      "id": "A",
      "name": "sensor A",
      "type": "device",
      "location": "D1 p.2 Table 1 row A",
      "quote": "At 20 °C, sensor A had a mean error of 3 mm.",
      "aliases": [
        "探头甲"
      ]
    },
    "M": {
      "id": "M",
      "name": "mean error",
      "type": "metric",
      "location": "D1 p.2 Table 1 row A",
      "quote": "At 20 °C, sensor A had a mean error of 3 mm.",
      "aliases": [
        "平均误差"
      ]
    }
  },
  "edges": {
    "e": {
      "id": "e",
      "from": "A",
      "to": "M",
      "relation": "measured",
      "scope": "20 °C",
      "value": "3 mm",
      "polarity": "affirmed",
      "location": "D1 p.2 Table 1 row A",
      "quote": "At 20 °C, sensor A had a mean error of 3 mm."
    }
  },
  "ambiguous": {},
  "review": [],
  "hits": [
    {
      "edge": {
        "id": "e",
        "from": "A",
        "to": "M",
        "relation": "measured",
        "scope": "20 °C",
        "value": "3 mm",
        "polarity": "affirmed",
        "location": "D1 p.2 Table 1 row A",
        "quote": "At 20 °C, sensor A had a mean error of 3 mm."
      },
      "source": {
        "id": "A",
        "name": "sensor A",
        "type": "device",
        "location": "D1 p.2 Table 1 row A",
        "quote": "At 20 °C, sensor A had a mean error of 3 mm.",
        "aliases": [
          "探头甲"
        ]
      },
      "target": {
        "id": "M",
        "name": "mean error",
        "type": "metric",
        "location": "D1 p.2 Table 1 row A",
        "quote": "At 20 °C, sensor A had a mean error of 3 mm.",
        "aliases": [
          "平均误差"
        ]
      }
    }
  ]
}
```

## 字段补充

需要增量导入时，边可加 source、version、evidence_type、supersedes 字段，均为字符串，supersedes 为空串表示首次记录。用 source、version、location 和关系内容确定去重键。工具保留附加字段；导入程序由执行者按实际数据格式实现。
