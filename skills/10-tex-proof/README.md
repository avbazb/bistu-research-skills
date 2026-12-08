# LaTeX 写作与编译 · 3.0

[官方题面](https://play.bohrium.com/challenge/product-arena-07-865de7e4/guide)

把源码修复、编译、看成品和解压重编分开做。先找真正引发后续报错的位置，再核对缺字、引用和图表。尤其检查新图是否真的出现在最终 PDF 里。

将本目录作为一个 Skill 加载，连同材料提出任务，例如“按本技能处理附件，按题目格式交付并核对来源”。执行顺序与异常处理见 SKILL.md。运行脚本需 Python 3.9+，默认使用标准库，附加工具见下。所有规则、脚本和示例随包提供，可在本地副本更新词表、字段和示例后重跑。相对输入路径从调用目录解析。建议运行 python run.py work.json audit.json，由程序保存 UTF-8 输出和执行记录。

tool.py 输入 log 路径或 text 日志串，输出首错和问题行上下文。可选 python build.py 工程/main.tex xelatex 全新目录，支持 pdflatex、xelatex、lualatex，需相应 TeX 发行版和 latexmk。脚本复制入口所在目录，保留原工程，240 秒超时。只读最终日志判断残留警告。缺渲染器可用平台 PDF 预览。

## 调用示例

将下方示例输入交给 Agent，提出以下任务。

> 请定位示例日志中的首要错误并给修复顺序。

示例答复

先查 main.tex 第 14 行的 badmacro 命令是否拼错、是否缺少定义或宏包。修正后重新编译，再看第 20 至 21 行是否仍超出版心。

## 配套工具实跑

在本目录运行 python tool.py demo，等效于 python tool.py example.json。正式调用替换为自己的中间记录。以下均为自编示例。新增可选参数和核查步骤见同目录 SKILL.md。

输入

```json
{
  "text": "main.tex:14: Undefined control sequence.\nl.14 \\badmacro\nOverfull \\hbox (3pt too wide) at lines 20--21"
}
```

工具输出示例

```json
{
  "pdf_check": null,
  "first_error": {
    "kind": "error",
    "line": 1,
    "context": [
      "main.tex:14: Undefined control sequence.",
      "l.14 \\badmacro",
      "Overfull \\hbox (3pt too wide) at lines 20--21"
    ]
  },
  "issues": [
    {
      "kind": "error",
      "line": 1,
      "context": [
        "main.tex:14: Undefined control sequence.",
        "l.14 \\badmacro",
        "Overfull \\hbox (3pt too wide) at lines 20--21"
      ]
    },
    {
      "kind": "layout",
      "line": 3,
      "context": [
        "Overfull \\hbox (3pt too wide) at lines 20--21"
      ]
    }
  ],
  "output_message": false
}
```

## 检查实际PDF的输入示例

将pdf-check.example.json复制到工作目录作为work.json，把log和path改成本次日志与PDF的路径；pages填写实际要求的页数，required填写应出现在PDF文字层中的内容。在工作目录运行：

```text
python "SKILL_DIR/run.py" work.json audit.json
```

SKILL_DIR替换为本资源目录。图像中的文字和公式仍按SKILL.md的步骤看页图核对。
