# 平台调用

仅在任务明确提供 /input/case.json 并要求 /app/output/result.json 时使用本页。

读取 case.json、任务文件和附件。以本次 output_contract 的语言、范围、字段、类型与路径为准，实际字段可能随案例变化。平台指定的时间和请求预算按本次环境执行。

把结果写入指定字段，附件路径必须实际存在。用 tool.py 的 inspect 命令查看 case_id 与 output_contract，check 命令可检查顶层字段。嵌套类型、枚举和内容需按契约逐项核对。普通任务无需创建这些平台路径。
