---
name: atomic-nanopub
description: "把论文结论拆成带证据的原子断言，导出结构化记录及 Nanopublication TriG 命名图。"
---

# 微型出版物

将论文中的结论整理为可以独立引用的记录，并按任务要求导出 Nanopublication TriG。

一条记录表达一个可独立判断的结论。比较双方、实验条件、指标单位、方向和来源随结论保存。观测值、理论保证、作者解释和你计算的差值分别标识。未测量的结果不写成否定结果。两个结论可分别为真时拆为两条。

为每条选出足够的证据。表格记录表号、行列、上层表头和脚注。条件在别页时，把该页一起加入 evidence。差值用 derivation 字符串写出操作数、算式、单位和舍入过程。一个字符串示例为“(12 - 15) / 15 * 100 = -20%，参照值为15”。

工具输入 claims 数组。每项的 id、subject、relation、object、scope、polarity、source、location、quote、creator 都是非空字符串。creator 填实际整理者，source 填实际引用的论文及版本。可选 evidence 是对象数组，各项含字符串 source、location、quote。输出的 trig 字符串必须保存为实际 .trig 文件。

用 RDFLib 等解析器读回导出物，按每条 Head 查到 Assertion、Provenance 和 PublicationInfo。检查主张能否追到来源，单独拿出一条仍能确定比较范围。稳定来源标识和本地记录标识分开。用户未要求发布时完成本地导出即可。

交独立文件或用户指定的合并文件、每条来源及实际解析查询结果。修改内容会生成新记录标识，保留前后对应关系。
## 文件与程序

本目录是 Skill 资源目录。README.md 和 example.json 解释配套程序的数据格式。先完成任务所需内容，再对值得机械检查的部分调用工具，无需为调用而把全文重录一遍。

工作目录是你保存本次输入副本和输出的目录。输入 JSON 中的相对文件路径以工作目录为准。运行时把下面命令里的 SKILL_DIR 换成资源目录的实际路径。

```text
python "SKILL_DIR/run.py" work.json audit.json
```

run.py 将工具返回结果写入 audit.json，另生成 audit.json.receipt.json，记录实际完成状态和输入校验值。启动失败时没有成功记录。review 非空表示需要阅读判断，不代表程序执行失败。示例只说明格式，不能代替本次材料。

普通调用按用户指定文件名交成果。若任务提供 /input/case.json 并要求 /app/output/result.json，另读 platform.md。
