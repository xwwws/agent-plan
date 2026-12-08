# 09 LangChain 框架接入与取舍

## 做什么

用 LangChain 重写一个模型+只读工具小功能，与第 07/08 阶段纯 Python 实现比较。

## 技术

LangChain、对应 Provider 集成包、Tools；复杂状态工作流才评估 LangGraph。

## 命令

```bash
source .venv/bin/activate
pip install langchain <对应的模型集成包>
pip freeze > requirements.txt
```

从官方文档确认真实 Provider 包名，别盲装占位符。只把框架代码放 `app/agent_runtime/langchain_agent.py`。对照两版的流式、错误、调试与代码量；收益不明显就保留原生 SDK。
