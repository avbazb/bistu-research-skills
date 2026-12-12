# 文献翻译

运行 python passages.py scope.json pages 可生成包含分句来源的译稿。复用其他版本时见 [翻译记忆](reuse.md)。

[官方题面](https://play.bohrium.com/challenge/product-arena-01-5a9928c1/guide)

翻译时保留原句位置，把最容易改变意思的词放回上下文判断。长文按段号续译，最后查漏段、术语漂移、数字和公式。碰到歧义会给出影响判断的具体差别。

## 开始使用

将整个目录加载为 Skill，按 [操作步骤](SKILL.md) 处理材料。在此目录内执行以下自编示例。示例把结果和执行记录写入当前目录，请为自己的任务另选输出名。

~~~sh
python selftest.py
python run.py example.json audit.json
python make.py recipe.json trial-output
~~~

自测会尝试删掉一段、把百分点换成百分比或丢掉不确定语气，检查提示。示例数据见 [example.json](example.json)。脚本用 Python 3.12 验证。处理 PDF 时使用 PyMuPDF 1.23 或更新版。可选安装 jsonschema 以核对更完整的本地输出约束。相对路径从运行命令的目录解析。

## 输入与输出

source 与 draft 是带 id、text 的段数组，source 可带 location，terms 是原词到译词的映射。review 对否定和限定词提示人工核义，跨语种出现提示很正常。数字与术语采用字面匹配，单位、同形异义和复合公式另查。

已有原文文本文件时，可以把 source 项写成 `{"id":"p3","text_path":"article.txt","lines":[44,51],"location":"PDF 第 3 页"}`。文件行号从 1 开始，包含首末两行。另传 text 时，程序会核对它与选中原文是否一致。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请翻译示例中的第 1 句，mean error 统一译为平均误差。

示例答复

在 20 °C 下，传感器 A 的平均误差为 3 mm。对应 D1 第 2 页表 1 的 A 行。

## 复核实际交付文件

对齐检查可直接运行 python3 "/skills/weekly-skill/run.py" work.json audit.json。参照 example.json，在 source 和 draft 中用相同的 id 标出对应段落，terms 用原词到目标词的映射。review 列出可能丢失的条件、否定、因果词和数字单位。逐条结合上下文判断。

示例中的 /skills/weekly-skill 请换成当前 Skill 的目录。[逐项复查引文和成品](proof.md)。
