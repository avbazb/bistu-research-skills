# 微型出版物 · 3.0

[官方题面](https://play.bohrium.com/challenge/product-arena-09-0e8befd4/guide)

把一句话里的不同结论拆开，又让各自的条件跟着走。证据和整理者分开放，导出可解析的 TriG。这样能单独核实某条断言，也能查到原文是谁写的、记录是谁整理的。

将本目录作为一个 Skill 加载，连同材料提出任务，例如“按本技能处理附件，按题目格式交付并核对来源”。执行顺序与异常处理见 SKILL.md。运行脚本需 Python 3.9+，默认使用标准库，附加工具见下。所有规则、脚本和示例随包提供，可在本地副本更新词表、字段和示例后重跑。相对输入路径从调用目录解析。建议运行 python run.py work.json audit.json，由程序保存 UTF-8 输出和执行记录。

claims 各项需字符串 id、subject、relation、object、scope、polarity、source、location、quote、creator。输出 records 和 trig。内容变化会生成新标识，修订时保留前后映射。可选 RDFLib 7 用 Dataset().parse(path, format="trig") 验语法。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请将示例测量结果导出为一条可回查的微型出版物。

示例答复

断言为传感器 A 在 20 °C 下的平均误差为 3 mm。来源为 D1 第 2 页表 1 的 A 行。将工具输出的 trig 字段解码后写入 measurement.trig，四个图分别记录关联、断言、来源和整理信息。

## 配套工具实跑

在本目录运行 python tool.py demo，等效于 python tool.py example.json。正式调用替换为自己的中间记录。以下均为自编示例。新增可选参数和核查步骤见同目录 SKILL.md。

输入

```json
{
  "claims": [
    {
      "id": "a1",
      "subject": "sensor A",
      "relation": "mean error",
      "object": "3 mm",
      "scope": "20 °C",
      "polarity": "affirmed",
      "source": "D1",
      "location": "D1 p.2 Table 1 row A",
      "quote": "At 20 °C, sensor A had a mean error of 3 mm.",
      "creator": "example editor"
    }
  ]
}
```

工具输出示例

```json
{
  "records": [
    {
      "id": "a1",
      "subject": "sensor A",
      "relation": "mean error",
      "object": "3 mm",
      "scope": "20 °C",
      "polarity": "affirmed",
      "source": "D1",
      "location": "D1 p.2 Table 1 row A",
      "quote": "At 20 °C, sensor A had a mean error of 3 mm.",
      "creator": "example editor"
    }
  ],
  "trig": "@prefix np: <http://www.nanopub.org/nschema#> .\n@prefix prov: <http://www.w3.org/ns/prov#> .\n@prefix d: <http://purl.org/dc/terms/> .\n@prefix x: <urn:local:field:> .\n<urn:local:np:1bde5057d828281b8e007618e183889363389264dce828d91ea2830379f81c81#head> { <urn:local:np:1bde5057d828281b8e007618e183889363389264dce828d91ea2830379f81c81> a np:Nanopublication ; np:hasAssertion <urn:local:np:1bde5057d828281b8e007618e183889363389264dce828d91ea2830379f81c81#assertion> ; np:hasProvenance <urn:local:np:1bde5057d828281b8e007618e183889363389264dce828d91ea2830379f81c81#provenance> ; np:hasPublicationInfo <urn:local:np:1bde5057d828281b8e007618e183889363389264dce828d91ea2830379f81c81#publication> . }\n<urn:local:np:1bde5057d828281b8e007618e183889363389264dce828d91ea2830379f81c81#assertion> { <urn:local:np:1bde5057d828281b8e007618e183889363389264dce828d91ea2830379f81c81#claim> x:subject \"sensor A\" ; x:relation \"mean error\" ; x:object \"3 mm\" ; x:scope \"20 °C\" ; x:polarity \"affirmed\" . }\n<urn:local:np:1bde5057d828281b8e007618e183889363389264dce828d91ea2830379f81c81#provenance> { <urn:local:np:1bde5057d828281b8e007618e183889363389264dce828d91ea2830379f81c81#assertion> prov:wasDerivedFrom <urn:local:np:1bde5057d828281b8e007618e183889363389264dce828d91ea2830379f81c81#evidence> . <urn:local:np:1bde5057d828281b8e007618e183889363389264dce828d91ea2830379f81c81#evidence> d:source \"D1\" ; x:location \"D1 p.2 Table 1 row A\" ; x:quote \"At 20 °C, sensor A had a mean error of 3 mm.\" . }\n<urn:local:np:1bde5057d828281b8e007618e183889363389264dce828d91ea2830379f81c81#publication> { <urn:local:np:1bde5057d828281b8e007618e183889363389264dce828d91ea2830379f81c81> d:creator \"example editor\" ; d:identifier \"a1\" . }\n"
}
```
