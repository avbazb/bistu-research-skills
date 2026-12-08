# 文献翻译 · 3.0

[官方题面](https://play.bohrium.com/challenge/product-arena-01-5a9928c1/guide)

翻译时保留原句位置，把最容易改变意思的词放回上下文判断。长文按段号续译，最后查漏段、术语漂移、数字和公式。碰到歧义会给出影响判断的具体差别。

将本目录作为一个 Skill 加载，连同材料提出任务，例如“按本技能处理附件，按题目格式交付并核对来源”。执行顺序与异常处理见 SKILL.md。运行脚本需 Python 3.9+，默认使用标准库，附加工具见下。所有规则、脚本和示例随包提供，可在本地副本更新词表、字段和示例后重跑。相对输入路径从调用目录解析。建议运行 python run.py work.json audit.json，由程序保存 UTF-8 输出和执行记录。

source 与 draft 是带 id、text 的段数组，source 可带 location，terms 是原词到译词的映射。review 对否定和限定词提示人工核义，跨语种出现提示很正常。数字与术语采用字面匹配，单位、同形异义和复合公式另查。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请翻译示例中的第 1 句，mean error 统一译为平均误差。

示例答复

在 20 °C 下，传感器 A 的平均误差为 3 mm。对应 D1 第 2 页表 1 的 A 行。

## 配套工具实跑

在本目录运行 python tool.py demo，等效于 python tool.py example.json。正式调用替换为自己的中间记录。以下均为自编示例。新增可选参数和核查步骤见同目录 SKILL.md。

输入

```json
{
  "source": [
    {
      "id": "s1",
      "location": "D1 p.2 Table 1 row A",
      "text": "At 20 °C, sensor A had a mean error of 3 mm."
    }
  ],
  "draft": [
    {
      "id": "s1",
      "text": "在 20 °C 下，传感器 A 的平均误差为 3 mm。"
    }
  ],
  "terms": {
    "mean error": "平均误差"
  }
}
```

工具输出示例

```json
{
  "aligned": [
    {
      "id": "s1",
      "source": "At 20 °C, sensor A had a mean error of 3 mm.",
      "draft": "在 20 °C 下，传感器 A 的平均误差为 3 mm。",
      "location": "D1 p.2 Table 1 row A",
      "reason": null
    }
  ],
  "review": [],
  "covered": 1,
  "expected": 1
}
```
