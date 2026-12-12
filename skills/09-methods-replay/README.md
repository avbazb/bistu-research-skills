# 方法与实验章节写作

[官方题面](https://play.bohrium.com/challenge/product-arena-05-64faa4a2/guide)

先把代码默认值、命令行覆盖和实际日志按运行编号对齐。出现冲突就查哪次运行生成了论文结果。复现记录分清完整重跑、外部输入、快照复算和仅审代码。

## 开始使用

将整个目录加载为 Skill，按 [操作步骤](SKILL.md) 处理材料。在此目录内执行以下自编示例。示例把结果和执行记录写入当前目录，请为自己的任务另选输出名。

~~~sh
python selftest.py
python run.py example.json audit.json
python make.py recipe.json trial-output
~~~

自测会检查抄错的参数、交付配置与运行记录冲突，以及直线零点的显示精度。示例数据见 [example.json](example.json)。脚本用 Python 3.12 验证。处理 PDF 时使用 PyMuPDF 1.23 或更新版。可选安装 jsonschema 以核对更完整的本地输出约束。相对路径从运行命令的目录解析。

## 输入与输出

observations 每条含 run、field、value、location，可带 unit。runs 与 required 指定预期实验和字段，files 可列出要核对的输入文件。工具按运行分组标出不同值和缺项并计算文件 SHA-256。核实单位换算、覆盖顺序和真实执行状态后再写正文。

正文用了与配置相同的算例时，在草稿中用 `{{calc:example.term_one}}` 指向配置的 `example.term_one`。执行 `python render_calculations.py config.json draft.md answer.md`，把配置里实算的中间值和结果写入稿件。记录展示精度时可在配置中保留计算值和相应的展示字符串。

对逐折计数规则，准备 `{"count_below":"3/2","pairs":[{"calibration":"0.2","candidate":"0.4"},{"calibration":"0.5","candidate":"0.5"}]}`，运行 `python check_paired_scores.py paired.json`。每一对分数须由同一个模型算出。示例中严格小于候选分数的校准分数有 1 个，打平有 1 个，因此 1 < 3/2，候选通过。把原文公式的比较方向与这份实际计数对照。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请根据示例配置和日志写实验温度，并列出还需补查的参数。

示例答复

运行 r1 的日志记录温度为 20 °C。核查记录单列配置默认值 25 °C，检查运行时是否覆盖默认值，并补查重复次数。

## 字段补充

runs 是运行 ID 字符串数组，required 是字段名字符串数组。design 中两份列表对齐前，保留读者原始命名与设置。settings 的每个键表示一个明确参数或处理位置，值为该配置的实际设置。

## 复核实际交付文件

可用 python3 "/skills/weekly-skill/run.py" work.json audit.json 查实参和冲突。observations 中每项给 run、field、json_file、pointer，例如 {"run":"r1","field":"batch","json_file":"log.json","pointer":"/train/batch"}。程序从原文件取值，若同时给 value 会核对抄录。final_config 可指向按运行编号、字段名嵌套的交付 JSON。日志只代表对应运行，出现矛盾就查执行命令及时间，另记判断依据。

示例中的 /skills/weekly-skill 请换成当前 Skill 的目录。[逐项复查引文和成品](proof.md)。

需要重算时让脚本直接读交付配置里的原始量。改动副本的一个输入，检查该输入影响的输出是否随之变化。正文写清共同条件和各组例外，使用“由左至右”或“只看当前位置之前”等完整方向，避免用“左向”代替两种相反的读法。把材料冲突和修改原因放在正文之外。
