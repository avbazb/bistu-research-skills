# 参考文献与引用管理 · 3.0

[官方题面](https://play.bohrium.com/challenge/product-arena-03-429cc14d/guide)

逐个事实分句核对实际来源，让每组引文支持紧邻的对象、数值和条件；确认支持范围后再处理版本、重复项和编号。

将本目录作为一个 Skill 加载，连同材料提出任务，例如“按本技能处理附件，按题目格式交付并核对来源”。执行顺序与异常处理见 SKILL.md。运行脚本需 Python 3.9+，默认使用标准库，附加工具见下。所有规则、脚本和示例随包提供，可在本地副本更新词表、字段和示例后重跑。相对输入路径从调用目录解析。建议运行 python run.py work.json audit.json，由程序保存 UTF-8 输出和执行记录。

refs 含 id、title、author、year、可选 doi。text 为已标记副本。工具输出 text、number、ordered、uncited 与 review，不自动合并版本。样式转换后重新查编号、上标和范围。工具离线运行。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请按首次出现顺序重排示例引文。

示例答复

校准步骤见[1]，温度记录见[1, 2]。文末依次列《传感器校准》和《温度记录》。这一步只处理编号，判断具体支持范围还要读两篇来源。

## 配套工具实跑

在本目录运行 python tool.py demo，等效于 python tool.py example.json。正式调用替换为自己的中间记录。以下均为自编示例。新增可选参数和核查步骤见同目录 SKILL.md。

输入

```json
{
  "refs": [
    {
      "id": "a",
      "title": "温度记录",
      "year": 2025,
      "author": "示例作者"
    },
    {
      "id": "b",
      "title": "传感器校准",
      "year": 2025,
      "author": "示例作者"
    }
  ],
  "text": "校准步骤见{{cite:b}}，温度记录见{{cite:a,b}}。"
}
```

工具输出示例

```json
{
  "text": "校准步骤见[1]，温度记录见[1, 2]。",
  "calculations": [],
  "number": {
    "b": 1,
    "a": 2
  },
  "ordered": [
    {
      "id": "b",
      "title": "传感器校准",
      "year": 2025,
      "author": "示例作者"
    },
    {
      "id": "a",
      "title": "温度记录",
      "year": 2025,
      "author": "示例作者"
    }
  ],
  "uncited": [],
  "review": []
}
```

## 字段补充

reported 出现时必须同时给 unit。tolerance 是允许的绝对差，单位与 reported 相同，默认零。存在舍入时按原文精度设置，例如 0.01。
