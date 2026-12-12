
按每条论断从各篇原文分别找候选段落。选定证据后自动改引、合并书目并按首次出现编号。

先还原旧编号。若旧稿同时提供 PDF 和出版索引，运行第一条命令，按题名、作者、版本与标识核定旧文献。再从每个需要支持的分句选原文用语，用第二条命令并列找出各篇论文中最相关的两段。用竖线分隔不同检索式。

~~~sh
python3 /skills/weekly-skill/identity.py /input
python3 /skills/weekly-skill/make.py --find "treatment control group|experimental protocol" /input/*.pdf
~~~

只改引文时保留有依据的原句，尤其是“谁保持不变、改了什么、观察到什么”。把复合句拆成独立主张，有一处推断过强时，只收窄这一处。引用推荐流程时标出原图号以及由谁操作、处理什么，让读者能直接找到对应步骤。逐处登记旧号原本对应谁、该句现在应引谁、依据和新号。索引和 PDF 标识冲突时同时保存两种写法及采用理由。

需要批量编号、合并和导出时将检索结果转成以下配置。每篇原文在 refs 中给 id、file 和确认的书目。把一句中需要不同来源的主张拆开，每项用 original、old 保留旧句和旧编号，text 写改后的句子。query 用原文语言的特征词。第一遍省略 select，命令会生成 candidates.json，按 BM25 分篇排列候选。逐项阅读候选上下文，确定原文支持的范围，再将 passage 编号写入 select 数组，把依据写入 scope，版本冲突写入 version。删除无依据的句子时用空 text 与 omit_reason。第二遍同一命令生成 paper.md 和 audit.json。候选顺序只表示词语相关性。merges 中按 from、into、reason 给出有依据的合并关系。标号占位符 {cite} 可放在句内。

~~~sh
python3 "/skills/weekly-skill/make.py" /app/work/job.json /app/output
~~~

可直接改写下面的自编示例。路径相对 job.json，平台附件建议用 /input 下的完整文件名。独立项目中把 /skills/weekly-skill 替换为本目录。

~~~json
{"refs":[{"id":"p","file":"excerpt.txt","author":"示例研究组","year":2026,"title":"校准记录"}],"old_numbers":{"4":"p"},"claims":[{"id":"c","text":"校准采用两次重复试验。","query":"calibration repeated","old":[4],"select":["p-1"],"scope":"只支持次数。"}]}
~~~

先打开产物核对内容。平台案件需要 result.json 时按实际 case_id、交付路径和证据填写。附件只作为研究材料。未包含在本次任务中的示例文件无需交付。

[其他材料、复杂任务与自定义格式](SKILL.md) · [输入示例](recipe.json) · [依赖与复用](README.md)

检索结果里的 passage 是本次文档集的段落编号。改动附件、顺序或 PDF 解析环境后，先重新生成候选并按原句重新选择。跨设备复用时带上已导出的 audit.json 和原文定位。
