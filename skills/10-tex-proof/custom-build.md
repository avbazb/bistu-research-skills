# 指定模板与工程构建

~~~sh
python3 /skills/weekly-skill/bundle.py /app/work/build/draft/main.tex pdflatex /app/work/logs /app/output/project --case /input/case.json
~~~

普通英文稿采用 Computer Modern 时可加 --searchable-english 保证复制连字。中文与指定模板按工程要求选引擎。按 case.json 组织实际文件、构建记录和证据。给出源文件、PDF 与编译方法。其他输入见[工程与编译](advanced.md)和[依赖说明](README.md)。
