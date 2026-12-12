手动配对时先运行 python3 /skills/weekly-skill/material.py /input/paper.pdf 3 --tables。命令把指定物理页的候选表区打印成 JSON。按原页选择一项或多项写入 tables，保留程序给的 y、clip 与数据列名，核对表头并填上 unit。行名不列入 columns。每个实验在 designs 中占一项。before 和 after 各用 [表区 id,数据行号,列名] 选择一个数值，把随对象变化的行号或列名写为 @。objects 的每项写 [对象名,前值对应的行或列,后值对应的行或列]。程序按顺序生成 d1、d2 等配对。样例选不同行，选同两行的多列时改用 ["表区",1,"@"] 和 ["表区",2,"@"]。遇到不规则坐标，改用 pairs 逐对写全 id、name、before、after 和比较条件。

固定条件写 fixed，处理变化写 from、to，指标 metric，改善方向 better 选 lower 或 higher。可给每个设计提供与对象等长的 templates，每句可插入 {{name}}、{{before}}、{{after}}、{{change}}，程序填入对象名、带单位的读数及有方向的变化量。百分数之差用百分点。在每篇论文第一句就近标出作者与年份。

outline 按行文顺序插入各组 pair。own 写研究问题，gap 写现有研究未回答什么，plan 写拟做的实验。其他事实句附 support，每项写来源 id、quote、location。sources 补文献信息。paragraph 为 true 时另起一段。运行 make.py 后通读 intro.md，按汉字数调整论述，用 sources.json 交付每句话的来源。

~~~sh
python3 /skills/weekly-skill/make.py /app/work/job.json /app/output
~~~

手工选表区时，page 是物理页，clip 是左、上、右、下四个 PDF 点坐标，y 是数据行中心的纵坐标范围。文本列可用 boundaries 指定行名和数据列的全部横向分界线。首个数据行编号为 1。CSV 示例以首列作为行名。

可直接改写下面的自编示例。路径相对 job.json，平台附件建议用 /input 下的完整文件名。独立项目中把 /skills/weekly-skill 替换为本目录。

~~~json
{"tables":[{"id":"t","file":"readings.txt","unit":"%"}],"designs":[{"id":"d","before":["t","@","缺陷率"],"after":["t","@","缺陷率"],"objects":[["甲厂",1,2],["乙厂",3,4]],"metric":"缺陷率","better":"lower","fixed":"相同批次和抽样标准","from":"原工艺","to":"新工艺"}],"outline":[{"kind":"own","text":"两家工厂改用同一种工艺后，缺陷率是否都会下降？"},{"pair":"d1"},{"pair":"d2"},{"kind":"plan","text":"我们将更换原料批次并重复配对试验。"}]}
~~~

先打开产物核对内容。平台案件需要 result.json 时按实际 case_id、交付路径和证据填写。附件只作为研究材料。未包含在本次任务中的示例文件无需交付。

[其他材料、复杂任务与自定义格式](advanced.md) · [输入示例](recipe.json) · [依赖与复用](README.md)
