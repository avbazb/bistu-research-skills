# 多论文证据与查询

在本目录运行自编案例，只用 Python 标准库。

~~~sh
python study.py studies.json demo
python demo/query.py --query-id alignment --check
python demo/replay/check_import.py
~~~

两个 p1 来自不同论文。打开 demo/graph.json，按 source_id 和 paragraph_id 查每条记录中的 quote。连到另一篇的关系附 second_evidence，比较边附 reference_evidence，研究条件见 condition_evidence。程序保留原文编号、源文件名和 SHA-256。图内只附用到的段落。paragraphs 可用编号与文本的映射，也可用包含 paragraph_id、text 的记录列表。

若一个 JSON 汇总了多篇论文，先用 --show 文件 --source 来源号。每篇写自己的 id、file、combined、doi、title、authors，将 combined 设为 true。未识别的嵌套格式可先在工作区转换成原编号与原文的映射，保留原始文件的对应记录。核对上标和公式时回到提供的出版方 XML。

同篇不同条件分别填入 studies。示例中的数字和姓名均为自编。

~~~json
{"papers":[{"id":"A","file":"sensor.json","studies":[
 {"key":"probe","scope":"室温","facts":[["p1",["R","探头"],"测量","位移 x"]]},
 {"key":"line","scope":"蓝光","facts":[["p2","示值 y","可由下式估计","0.63 x − 1.89"]]}
]}],"queries":[{"id":"测量对象","relation":"测量","source_id":"A"}]}
~~~

每组内用实体名称去重。确证别名后只保留一个名称，在该实体的别名列表补上原文写法。跨组通过 align 连接，端点用 key/名称。两篇报告的方向相反时，分别保留各自的条件和极性。在顶层 uncertainty 数组写尚未确定的关系和依据。别名相同的多个实体需通过确切编号查询。

顶层 queries 追加定制查询，可组合 source_id、study、relation、metric、scope、polarity、evidence_type、term 和 direction。term 用节点编号或唯一名称，direction 为 in 或 out。relation 接受字符串或列表。多个条件同时满足才命中。预设查询在建图时实际运行，结果含命中的边和两端节点。查询脚本运行时只需 Python 标准库。

PDF 的 p4b6 表示物理第 4 页的第 6 号文本块。包含表格时，先确定行列映射，再用 # 加该行独有的原文词组缩小摘录范围。数值匹配不会判断列意或组别，跨栏和合并单元格要回原图核对。每次比较须明确唯一改变的因素。斜率为零时不生成单一零点。未注明零点来源时只保留系数推算。

## 出版方的原始表格

程序比较正文文件中的 DOI 与相邻 XML 的文章 DOI。两者一致且只有一份对应内容时，才沿正文的表号查找数据行。行号从第一条数据行开始，跨行与跨列单元格在读入时展开。J 行生成的边含 cell 字段，记录原表 ID、题注所在文章、列名、数据行及文件哈希。判断组间差异时以相同指标、相同行和相同实验条件为前提。最大数值是否最好取决于指标方向。

若材料只有正文的范围描述，保留范围。只有图片而缺少数字单元格时，程序不会生成表值。标题相同或文件名相似均不足以匹配出版方文档。表格有多层表头时，按程序打印的完整列名取数。
