# 05 用户与聊天 API

## 做什么

增加会话/消息表和 CRUD。每个请求从 JWT 得到 user_id，所有读取、修改都检查资源归属。

## 技术

SQLAlchemy 外键/关系、Alembic、Pydantic Schema、分页和 HTTP 状态码。

## 命令

```bash
alembic revision --autogenerate -m "create conversations and messages"
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

通过 `/docs` 创建会话、写入消息、读取历史。用两个账号验证互相不能读取对方会话。表结构和 API 见路线 `05_用户与聊天API.md`。
