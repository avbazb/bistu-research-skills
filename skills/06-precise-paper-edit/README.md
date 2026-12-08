# 学术语言润色 · 3.0

[官方题面](https://play.bohrium.com/challenge/product-arena-02-7051d92d/guide)

逐句区分事实错误、会改变理解的歧义和普通措辞偏好。给原句、原因和最小替换。脚本能按编号采纳建议，发现原文已被手改就保留手改并报告冲突。

将本目录作为一个 Skill 加载，连同材料提出任务，例如“按本技能处理附件，按题目格式交付并核对来源”。执行顺序与异常处理见 SKILL.md。运行脚本需 Python 3.9+，默认使用标准库，附加工具见下。所有规则、脚本和示例随包提供，可在本地副本更新词表、字段和示例后重跑。相对输入路径从调用目录解析。建议运行 python run.py work.json audit.json，由程序保存 UTF-8 输出和执行记录。

source 和 draft 是带 id、text 的片段数组，draft 带 reason，source 可带 location。可选 terms、current 和 accept（采纳 ID 数组）。aligned 给字符差异，selected 给选择后的片段，默认保留原文。按原文分隔符回填副本。review 的词面提醒需结合语义判断。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请只改示例中容易让人选错样本的句子。

示例答复

研究人员将每组样本分别按误差从大到小排序，复核每组的前十个样本。修改理由单列，原句可能被读成只复核误差较大的那一组。

## 配套工具实跑

在本目录运行 python tool.py demo，等效于 python tool.py example.json。正式调用替换为自己的中间记录。以下均为自编示例。新增可选参数和核查步骤见同目录 SKILL.md。

输入

```json
{
  "source": [
    {
      "id": "s",
      "text": "两组中误差较大的样本接受复核。",
      "location": "方法第2段，记录注明每组取前十"
    }
  ],
  "draft": [
    {
      "id": "s",
      "text": "研究人员在每组内按误差从大到小排序，分别复核前十个样本。",
      "reason": "原句可能让人只选一组。记录要求两组各取十个。"
    }
  ],
  "accept": [
    "s"
  ]
}
```

工具输出示例

```json
{
  "aligned": [
    {
      "id": "s",
      "source": "两组中误差较大的样本接受复核。",
      "draft": "研究人员在每组内按误差从大到小排序，分别复核前十个样本。",
      "location": "方法第2段，记录注明每组取前十",
      "reason": "原句可能让人只选一组。记录要求两组各取十个。",
      "edits": [
        {
          "start": 0,
          "end": 1,
          "old": "两",
          "new": "研究人员在每"
        },
        {
          "start": 2,
          "end": 3,
          "old": "中",
          "new": "内按"
        },
        {
          "start": 5,
          "end": 6,
          "old": "较",
          "new": "从"
        },
        {
          "start": 7,
          "end": 8,
          "old": "的",
          "new": "到小排序，分别复核前十个"
        },
        {
          "start": 10,
          "end": 14,
          "old": "接受复核",
          "new": ""
        }
      ]
    }
  ],
  "review": [],
  "covered": 1,
  "expected": 1,
  "selected": [
    {
      "id": "s",
      "text": "研究人员在每组内按误差从大到小排序，分别复核前十个样本。",
      "location": "方法第2段，记录注明每组取前十"
    }
  ]
}
```

## 字段补充

current 是与 source 同格式的对象数组，每项含字符串 id、text。省略时采用 source。accept 是字符串 ID 数组。reason 放在 draft 对象中。selected 为实际保留或采纳后的对象数组。
