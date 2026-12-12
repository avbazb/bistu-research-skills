# 文献翻译

先从原文排好双语对照，锁定术语、数字、引文与行内公式。改稿时只翻译变动的段落。

读任务和输出格式。每段给一个 id 和 text，或写 file、page、clip，坐标按物理页左上角起算。跨栏段落用 regions 依次列出多个这样的区域。start 为保留的首句开头，end 为下一段开头，joins 指明印刷换行的修复。首次不写 translations，运行下方命令，按 segments.json 对照原文，把 to-translate.json 另存成译文文件，按原意翻译，⟦1⟧ 之类的标记可随语序移动。再在 job 中把 translations 设为译文文件路径并重跑，得到 zh.md、pairs.json、terms.json、review.md。也可直接给完整译文。把上一版 memory.json 的路径写入 memory，仅复用原文、术语和 context 完全相同的译段。按研究场景设置 context。对逐段覆盖、数量所指和例外条件做最后通读，解释写进 notes。

~~~sh
python3 "/skills/weekly-skill/make.py" /app/work/job.json /app/output
~~~

可直接改写下面的自编示例。路径相对 job.json，平台附件建议用 /input 下的完整文件名。独立项目中把 /skills/weekly-skill 替换为本目录。

~~~json
{"context":"独立测试集","pieces":[{"id":"s1","file":"excerpt.txt"}],"terms":{"samples":"样本"},"translations":{"s1":"研究人员只保留了 ⟦1⟧ 个⟦2⟧。"}}
~~~

先打开产物核对内容。平台案件需要 result.json 时按实际 case_id、交付路径和证据填写。附件只作为研究材料。未包含在本次任务中的示例文件无需交付。

[其他材料、复杂任务与自定义格式](advanced.md) · [输入示例](recipe.json) · [依赖与复用](README.md)
