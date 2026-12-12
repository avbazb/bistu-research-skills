# 学术语言润色

[官方题面](https://play.bohrium.com/challenge/product-arena-02-7051d92d/guide)

逐句区分事实错误、会改变理解的歧义和普通措辞偏好。给原句、原因和最小替换。脚本能按编号采纳建议，发现原文已被手改就保留手改并报告冲突。

## 开始使用

将整个目录加载为 Skill，按 [操作步骤](SKILL.md) 处理材料。在此目录内执行以下自编示例。示例把结果和执行记录写入当前目录，请为自己的任务另选输出名。

~~~sh
python selftest.py
python run.py example.json audit.json
python make.py recipe.json trial-output
~~~

自测会检查手工改动能否保留，测试把相关性改成因果、丢失限定和错把斜率当总量比例的情形。示例数据见 [example.json](example.json)。脚本用 Python 3.12 验证。处理 PDF 时使用 PyMuPDF 1.23 或更新版。可选安装 jsonschema 以核对更完整的本地输出约束。相对路径从运行命令的目录解析。

## 输入与输出

source 和 draft 是带 id、text 的片段数组，draft 带 reason，source 可带 location。可选 terms、current 和 accept（采纳 ID 数组）。aligned 给字符差异，selected 给选择后的片段，默认保留原文。按原文分隔符回填副本。review 的词面提醒需结合语义判断。

校对近似计算或排序步骤时，按 SKILL.md 的命令先实算，再把结果填进清稿及依据。对按名次取校准阈值的段落，可用 `check_order_statistic.py` 对照原文排序方向。公式名次为 `ceil((n+1)×目标覆盖率)` 时，名次参数填 `auto`。清稿交代读者应怎样计算，修改依据保留原文位置和排序核算。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请只改示例中容易让人选错样本的句子。

示例答复

研究人员将每组样本分别按误差从大到小排序，复核每组的前十个样本。修改理由单列，原句可能被读成只复核误差较大的那一组。

## 字段补充

current 是与 source 同格式的对象数组，每项含字符串 id、text。省略时采用 source。accept 是字符串 ID 数组。reason 放在 draft 对象中。selected 为实际保留或采纳后的对象数组。

## 复核实际交付文件

逐句改动可用 python3 "/skills/weekly-skill/run.py" work.json audit.json。参考 example.json，为 draft 中每个改动填 type、reason 和 support，原稿与改稿沿用同一 id。工具检查否定、语气、数值与单位变化，生成可逆的替换位置。accept 只填决定采用的条目，clean 为所选条目合成的文本。

示例中的 /skills/weekly-skill 请换成当前 Skill 的目录。[逐项复查引文和成品](proof.md)。
