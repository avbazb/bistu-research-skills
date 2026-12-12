# 参考文献与引用管理

已经按原文核实的重复条目，可以在输入的 `merges` 中写成 `[{"from":"旧键","into":"保留键","reason":"已核实的合并依据"}]`。程序先重写标记再按首次引用顺序编号。输出的 `merges` 保留原键、最终保留键和新编号，循环映射会报错。

[官方题面](https://play.bohrium.com/challenge/product-arena-03-429cc14d/guide)

逐个事实分句核对实际来源，让每组引文支持紧邻的对象、数值和条件；确认支持范围后再处理版本、重复项和编号。

## 开始使用

将整个目录加载为 Skill，按 [操作步骤](SKILL.md) 处理材料。在此目录内执行以下自编示例。示例把结果和执行记录写入当前目录，请为自己的任务另选输出名。

~~~sh
python selftest.py
python run.py example.json audit.json
python make.py recipe.json trial-output
~~~

自测会重排含有区间号的正文、题注与附录，检查合并后的书目及失效引文号。示例数据见 [example.json](example.json)。脚本用 Python 3.12 验证。处理 PDF 时使用 PyMuPDF 1.23 或更新版。可选安装 jsonschema 以核对更完整的本地输出约束。相对路径从运行命令的目录解析。

## 输入与输出

refs 含 id、title、author、year、可选 doi。text 为已标记副本。工具输出 text、number、ordered、uncited 与 review，不自动合并版本。样式转换后重新查编号、上标和范围。工具离线运行。

正文和题注已有一份 Markdown 草稿时，用 `python run.py references.json audit.json --draft draft.md --numbered answer.md` 直接写出编号稿。references.json 可只提供书目、合并映射和核算信息。保留审校文件中的原编号与新编号对应，检查最终成稿的就近引用。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请按首次出现顺序重排示例引文。

示例答复

校准步骤见[1]，温度记录见[1, 2]。文末依次列《传感器校准》和《温度记录》。这一步只处理编号，判断具体支持范围还要读两篇来源。

## 字段补充

reported 出现时必须同时给 unit。tolerance 是允许的绝对差，单位与 reported 相同，默认零。存在舍入时按原文精度设置，例如 0.01。

## 复核实际交付文件

顺序编码稿可用 python3 "/skills/weekly-skill/run.py" work.json audit.json。参照 example.json 准备 text、refs 和有证据的 merges。原稿全为数字方括号引用时，加入 "old_numbers":{"8":"原文献ID","9":"另一ID"}，可解析 [8–9] 并输出每处新旧号 occurrences、按顺序的 numbered_refs 和清稿 text。含方括号数组或年份时，只把实际引文改写为 {{cite:文献ID}} 后再编号。

示例中的 /skills/weekly-skill 请换成当前 Skill 的目录。[逐项复查引文和成品](proof.md)。
