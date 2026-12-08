# 12 MCP 与工具接入

## 做什么

建立本地 MCP Server 暴露一个只读工具，再让 Agent 后端的 MCP Client 发现和调用。

## 技术

MCP Python SDK、MCP Client/Server、Tools/Resources/Prompts、传输和授权。

## 命令

```bash
source .venv/bin/activate
pip install 'mcp[cli]'
pip freeze > requirements.txt
```

SDK 版本以官方文档当前版本为准。先运行官方 quickstart，再让 Agent 调用 `get_time` 或只读统计。不要把生产秘密直接暴露给 MCP Server。
