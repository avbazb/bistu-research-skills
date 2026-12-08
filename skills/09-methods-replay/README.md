# 方法与实验章节写作 · 3.0

[官方题面](https://play.bohrium.com/challenge/product-arena-05-64faa4a2/guide)

先把代码默认值、命令行覆盖和实际日志按运行编号对齐。出现冲突就查哪次运行生成了论文结果。复现记录分清完整重跑、外部输入、快照复算和仅审代码。

将本目录作为一个 Skill 加载，连同材料提出任务，例如“按本技能处理附件，按题目格式交付并核对来源”。执行顺序与异常处理见 SKILL.md。运行脚本需 Python 3.9+，默认使用标准库，附加工具见下。所有规则、脚本和示例随包提供，可在本地副本更新词表、字段和示例后重跑。相对输入路径从调用目录解析。建议运行 python run.py work.json audit.json，由程序保存 UTF-8 输出和执行记录。

observations 每条含 run、field、value、location，可带 unit。runs 与 required 指定预期实验和字段，files 可列出要核对的输入文件。工具按运行分组标出不同值和缺项并计算文件 SHA-256。核实单位换算、覆盖顺序和真实执行状态后再写正文。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请根据示例配置和日志写实验温度，并列出还需补查的参数。

示例答复

运行 r1 的日志记录温度为 20 °C。核查记录单列配置默认值 25 °C，检查运行时是否覆盖默认值，并补查重复次数。

## 配套工具实跑

在本目录运行 python tool.py demo，等效于 python tool.py example.json。正式调用替换为自己的中间记录。以下均为自编示例。新增可选参数和核查步骤见同目录 SKILL.md。

输入

```json
{
  "observations": [
    {
      "run": "r1",
      "field": "temperature",
      "value": 25,
      "unit": "°C",
      "location": "defaults.json /temperature"
    },
    {
      "run": "r1",
      "field": "temperature",
      "value": 20,
      "unit": "°C",
      "location": "run.log L4"
    }
  ],
  "required": [
    "temperature",
    "repetitions"
  ]
}
```

工具输出示例

```json
{
  "matrix": [
    {
      "run": "r1",
      "field": "temperature",
      "evidence": [
        {
          "run": "r1",
          "field": "temperature",
          "value": 25,
          "unit": "°C",
          "location": "defaults.json /temperature"
        },
        {
          "run": "r1",
          "field": "temperature",
          "value": 20,
          "unit": "°C",
          "location": "run.log L4"
        }
      ]
    }
  ],
  "review": [
    [
      "r1",
      "temperature",
      "conflict"
    ],
    [
      "r1",
      "repetitions",
      "missing"
    ]
  ],
  "files": [],
  "comparisons": [],
  "design": null
}
```

## 字段补充

runs 是运行 ID 字符串数组，required 是字段名字符串数组。design 中两份列表对齐前，保留读者原始命名与设置。settings 的每个键表示一个明确参数或处理位置，值为该配置的实际设置。
