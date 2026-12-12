---
name: methods-replay
description: "从代码、配置、日志和结果撰写可复现的方法与实验章节，排查版本和参数冲突。"
---

# 方法与实验章节写作

先读任务、输出字段和材料目录。method 里用一句话说明每个输入代表什么。给加权计算写明权重分配给哪些观测，等权也可用于数值不同的观测。可在 field_labels 里给出各字段的含义和单位。程序自动用首条记录展开计算示例，并将每条记录的筛选字段放在判断旁边。区分研究方法、规定采用的配置、实际跑出的日志。按运行编号把实际命令、输入、参数、对照和输出对应起来。原文没交代的实验参数留在待确认项。

**遇到线性方程的显示精度问题**，先用原文印出的斜率和截距计算。保留末尾零。假设两个系数分别四舍五入到所印末位，程序用两端各半个末位单位求预测值和零点的可能范围。正文分别写印刷系数的代入值、带上述假设的范围和文中报告值，别把系数舍入影响写成预测置信区间。未给零点时省略 --reported-zero。下面示例为 y=0.40x−1.10，求 x=8 时的值，并核对作者写的零点 2.8。

~~~sh
python3 /skills/weekly-skill/linear_check.py 0.40 -1.10 --x 8 --reported-zero 2.8 --rounded
~~~

**写清来源和已完成的工作。** 配对模式从原始记录自动生成逐项来源表。对照设置、数据版本、环境或旧日志的取舍，可在 job.json 顶层写 origins，按 [{"item":"批量","value":"32","source":"训练记录的 batch 字段","basis":"本次运行最后一次记录"}] 的格式逐项填写。交付前读一次 task.md，按请求的范围判定工作是否完成。只要求据材料写作和复算时，核对正文、计算、来源和交付文件。未要求的重新训练不在完成条件内。分析证据不足之处写在 uncertainty。若确有指定工作缺失，用 partial 并指出具体交付缺口。

**比较多次运行时**，若指定两组并按种子、数据划分或批次配对，使用配对模式。它按列选出合格的运行，每组每个配对键只纳入一条，生成均值、样本标准差、逐对差、未采用记录的原因和可编辑 pairs.csv。下例按 CSV 列名填写，遇到不同名称直接替换。where 写本次研究规定，match 写所有要固定的条件，包括实际学习率、模型版本、随机种子和划分。若某条件已用 where 固定为单值，可省去对应的配对键。不同实验以运行日志记录的实际参数为准。

~~~json
{"records_file":"/input/results.csv","paired":{"id":"run_id","group":"strategy","arms":["base","new"],"metric":"accuracy","label":"准确率","unit":"%","scale":100,"match":["seed","model"],"where":{"status":"ok","set":"test"}},"method":"写明模型、训练设置与数据版本","protocol":"写明分组与入选依据","history":"列出旧稿或默认配置与实际运行的差别","boundary":"列明材料缺口和复做方法"}
~~~

**按公式逐条重算时**，把取自原文的公式和当前规则填进一份 job.json。下面的命令一次写出 methods.md、config.json、replay.py、deltas.json，执行程序并打印每一行的中间量、得分、筛选原因。配对和逐行模式均用此命令。平台任务可在 job.json 另加 delivery，一并生成 result.json。

~~~sh
python3 /skills/weekly-skill/make.py /app/work/job.json /app/output
~~~

~~~json
{"records_file":"/input/measurements.json","settings":{"digits":2,"scale":100},"definitions":{"ratio":"hits / total"},"formula":"scale * ratio","rules":[{"field":"total","op":">=","limit":30}],"method":"命中数除以试验次数后乘以一百。"}
~~~

数据可内嵌在 records。正数列表求几何平均用 geomean(values)，逐项取对数后平均用 mean(log(values))。中间量按 definitions 的键顺序计算。支持四则、幂、下标、条件表达式、log、log2、log10、exp、sqrt、prod、sum、len、min、max、abs、mean、median、geomean、ceil、floor。用 source、method、boundary、protocol、history 分开写公式出处、变量、边界、现行规定、历史日志。只有确需对照时加 variants，写法见 [recipe.json](recipe.json)。重算边界时替换单个输入再运行 python3 /app/output/replay.py 新配置.json /app/work/重算.json。

records_file 只在生成时读取。导出的 config.json 已内嵌原记录。重算新数据时修改其中的 records，不要在交付程序中另读 /input。把源码、配置复制到新目录运行一次，确保别人离开原环境也能复做。保留程序生成的逐项公式和中间量。

若输出要求 result.json，可在 job.json 中加入 delivery 对象，其中 case 是 /input/case.json，result 是按题面填写的各字段。核对数值、来源和交付文件后按实际完成情况填 status。完整交付时用 completed，仍有未完工作时用 partial 并指出缺项。来源缺少实验细节可写明缺口和影响。不需要额外生成测试程序。

**写方法与实验章节、没有逐行计算时**，直接从实跑材料写作，保留数据版本、划分、执行步骤、环境、参数、重复与评价方式，交代关键设置和限制。多次运行存在冲突时按[运行记录的选择与整理](platform.md)处理。复杂程序见[其他算法](advanced.md)。独立项目去掉 delivery，在本目录运行 python make.py recipe.json trial-output。
