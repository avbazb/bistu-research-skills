---
name: citation-fit
description: "核验引用能支持的具体论断，处理文献版本、重复记录、顺序编码和正文文末双向检查。"
---

# 参考文献与引用管理

先保留旧稿，只修正引文和证据确实不支持的片段。论文成稿写学术内容，错引经过和版本冲突写入审校记录。

若有 PDF、旧编号或出版索引，先生成可编辑书目。导出时选下面两种方式中的一种。旧稿按位置改引时保留原文中的数字引文。拆分成 claims 逐句重写时，每处给一个分句，text 内用 {cite} 表示引文位置，新编号由程序统一生成。

~~~sh
python3 /skills/weekly-skill/identity.py /input /app/work/refs.json
~~~

按作者、题名、年份与版本核对 publication_candidates，补齐 refs 中缺失的书目信息。正式索引与 PDF 刊头的 DOI 冲突时，确认同一出版版本后采用正式索引记录方便检索，在 identities 内保留原印标识与采用依据。旧编号从原书目还原，不能从句子该引用什么倒推。重复项在 merges 指明合并的 from、into、reason。

修正旧稿的引文时先保留正文和原有范围，逐处核对证据。只改写确实超出证据的片段。原文没有的限定词、方法细节、旧编号错在何处，都放在 audit.json。正文不评论修订过程。

按出现位置改引时，把旧稿原文写入 original。old_numbers 还原旧编号。occurrences 的键是引文在原文中第几次出现，一处并列引文算一次。use 是改引对象，未列出的沿用原指向。对超出证据的推断，edits 只替换两处引文之间需要更正的原文。下面示例仅把第一处改引乙文，保留第二处。

~~~json
{"original":"实验装置见[5]。标定顺序见[5]。","old_numbers":{"5":"a"},"refs":[{"id":"a","title":"甲文","author":"作者甲","year":2023},{"id":"b","title":"乙文","author":"作者乙","year":2024}],"occurrences":{"1":{"use":["b"],"evidence":"乙文图1","scope":"仅指实验装置"},"2":{"use":["a"],"evidence":"甲文第2节","scope":"标定步骤"}}}
~~~

用 python3 /skills/weekly-skill/make.py /app/work/job.json /app/output 同时生成 paper.md、audit.json。merges 每项用 from、into、reason 保留合并依据。用[按原文检索](batch.md)找最相关的段落，回到论文核对。


审核最后成稿，逐处从新号查回文献、证据和支持范围。原稿里的数字、图号、术语和比较条件保留在对应句中。按任务要求输出，若需要 result.json，附原 case_id、产物相对路径和证据，最后执行 python3 /skills/weekly-skill/check_output_contract.py /input/case.json /app/output/result.json。

[查找证据和批量改引](batch.md) · [手工书目与其他格式](advanced.md) · [命令示例](README.md)
