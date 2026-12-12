
从研究问题出发写引言。让读者看清每项研究改了哪个条件、对谁起作用、还有什么要验证。用任务要求的语言写完整篇文章，数字与出处放在同一句或相邻句中。

读任务和输出格式。涉及论文实验时，先运行下面两条命令。第一条从同一表的多组处理与参照、不同表中固定条件与列名的交集找出候选配对。第二条列出题注、对照组及讨论，供你确认研究设计。

~~~sh
python3 /skills/weekly-skill/make.py --pairs /input/*.pdf
python3 /skills/weekly-skill/locate.py /input/*.pdf
~~~

如果问一项策略对多个对象的收益，每个对象都需要处理前和处理后的值。按原文选择前后条件。若一张表按训练比例分列，另一张表把训练比例写在题注里，先从第一张表取相同训练比例，再到第二张表取相同数据集。不同模型在同一个条件下的排名回答的是另一个问题。

找到正确的 within 或 across 组，就直接按组名生成实验句，避免手抄单元格。把下面示例改成 job.json。每篇研究选一组或多组，column 从 1 开始只数读数列。确认原文的指标和单位，百分数填 %。按输出顺序，id 为 a 的实验生成 a1、a2 等句子。实验内有多项条件改变时，from 和 to 写完整配置。

~~~json
{"experiments":[{"id":"a","file":"/input/paper.pdf","group":"within1","column":1,"unit":"%","metric":"缺陷率","better":"lower","fixed":"同一抽样方法和生产批次","from":"原工艺","to":"新工艺","citation":"作者（年份）报告，"}],"outline":[{"kind":"own","text":"两家工厂改用新工艺后，缺陷率的变化方向是否一致？"},{"pair":"a1","paragraph":true},{"pair":"a2"},{"kind":"gap","text":"现有数据只覆盖一个生产批次。"},{"kind":"plan","text":"我们将更换批次，在每个批次内配对比较两套工艺。"}]}
~~~

~~~sh
python3 /skills/weekly-skill/make.py /app/work/job.json /app/output
~~~

intro.md 和 sources.json 同时生成。按段落连贯性修改模板或提纲后再生成。templates 可给每个对象一条中文句式，用 {{name}}、{{before}}、{{after}}、{{change}} 直接填入对象、带单位的前后值和有方向的变化量。若句子已有“上升”或“下降”，用 {{delta}} 只填绝对差及单位。写清指标是越高越好还是越低越好。通读成稿，留意中英文混写、数字的归属和篇幅。

没有匹配组或按任务列选取读数时用[手动选列](manual.md)，同一份配置可以混用两种来源。方法原理、其他事实句在 outline 中填写 kind、text 和 support，每个来源含 id、quote、location，来源目录写入 sources。纯文字综述见[写作步骤](SKILL.md)。本地可运行 python make.py recipe.json trial-output 体验手动选列示例。
