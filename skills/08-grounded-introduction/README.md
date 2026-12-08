# 引言与相关工作写作 · 3.0

[官方题面](https://play.bohrium.com/challenge/product-arena-04-4b82ad21/guide)

按研究问题组织文献，把不同方法放在相同条件下比较。用最接近的已有研究反查拟写的创新点，删掉材料撑不住的“首次”，然后把证据放在具体论断旁。

将本目录作为一个 Skill 加载，连同材料提出任务，例如“按本技能处理附件，按题目格式交付并核对来源”。执行顺序与异常处理见 SKILL.md。运行脚本需 Python 3.9+，默认使用标准库，附加工具见下。所有规则、脚本和示例随包提供，可在本地副本更新词表、字段和示例后重跑。相对输入路径从调用目录解析。建议运行 python run.py work.json audit.json，由程序保存 UTF-8 输出和执行记录。

sources 含 id、text 和可比条件 scope。claims 含 id、kind（prior、comparison、gap 或 own）、text、support 数组，每条支持给 id、quote、location。gap 另给 boundary。coverage 可反查一篇文章支持哪些句子，review 是待复核项。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请根据示例来源写一句相关工作。

示例答复

已有研究在 20 °C 下测得传感器 A 的平均误差为 3 mm [D1]。若研究问题涉及温度变化，下一句可以提出“温度变化时，测量误差如何变化？”。

## 配套工具实跑

在本目录运行 python tool.py demo，等效于 python tool.py example.json。正式调用替换为自己的中间记录。以下均为自编示例。新增可选参数和核查步骤见同目录 SKILL.md。

输入

```json
{
  "sources": [
    {
      "id": "D1",
      "text": "At 20 °C, sensor A had a mean error of 3 mm.",
      "scope": "20 °C"
    }
  ],
  "claims": [
    {
      "id": "c",
      "kind": "prior",
      "text": "在 20 °C 下，传感器 A 的平均误差为 3 mm [D1]。",
      "support": [
        {
          "id": "D1",
          "quote": "At 20 °C, sensor A had a mean error of 3 mm.",
          "location": "D1 p.2 Table 1 row A"
        }
      ]
    }
  ]
}
```

工具输出示例

```json
{
  "claims": {
    "c": {
      "id": "c",
      "kind": "prior",
      "text": "在 20 °C 下，传感器 A 的平均误差为 3 mm [D1]。",
      "support": [
        {
          "id": "D1",
          "quote": "At 20 °C, sensor A had a mean error of 3 mm.",
          "location": "D1 p.2 Table 1 row A"
        }
      ]
    }
  },
  "coverage": {
    "D1": [
      "c"
    ]
  },
  "unused": [],
  "review": []
}
```

## 字段补充

scope 只放在 sources 的每项中，并填写字符串。arms 放在 support 的每项中，是至少两个不同对象名称组成的字符串数组。
