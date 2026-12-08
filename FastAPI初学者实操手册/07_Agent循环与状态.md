# 07 Agent 循环与状态

## 做什么

实现“请求模型→判断文本/工具请求→执行工具→回传结果→继续模型”的有上限循环。

## 技术

Python 循环、模型 Tool Calling、PostgreSQL 持久状态、Redis 短期锁、超时、取消、日志。

## 命令

```bash
pip install redis
pip freeze > requirements.txt
uvicorn app.main:app --reload --port 8000
```

先确认 VM Redis 容器健康，再配置 `REDIS_URL` 并用 Redis Python client 做 PING。AgentService 设置 `MAX_TOOL_ROUNDS=5`，用 Redis `SET ... NX EX ...` 获取会话锁；PostgreSQL 保存任务记录。测试直接回答、工具失败、达到上限、并发请求和锁过期。
