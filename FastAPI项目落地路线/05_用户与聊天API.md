# 05 用户与聊天 API

## 本阶段结果

实现多用户隔离的会话和消息 API：用户创建会话、发消息、读取历史；所有资源归属经过 JWT 用户校验。

## 数据表

- `users`：账号信息与密码哈希。
- `conversations`：id、owner_user_id、title、created_at、updated_at。
- `messages`：id、conversation_id、role、content、created_at、metadata。
- 为外键、owner 和时间排序字段建立合适索引。

用 Alembic 迁移创建表。消息角色先限制为 `user`、`assistant`、`system`、`tool`，后续 Agent 工具流程会用到。

## API 顺序

1. `POST /api/v1/conversations`：创建当前用户的会话。
2. `GET /api/v1/conversations`：只列出当前用户会话，支持分页。
3. `GET /api/v1/conversations/{id}/messages`：验证会话属于当前用户，再按时间读取。
4. `POST /api/v1/conversations/{id}/messages`：校验归属并保存用户消息。
5. 当前阶段可返回固定助手回显，先验证数据闭环。

每个查询都要附上当前用户 ID 条件。不能先按会话 ID 查询后就直接相信资源属于调用者。

## MVC 分层

- `routes/conversations.py`：解析 HTTP 参数、认证依赖、调用 Service。
- `schemas/conversation.py`：创建、更新、读取的 Pydantic Schema。
- `services/conversation_service.py`：会话规则和用例流程。
- `repositories/conversation_repository.py`：SQLAlchemy 查询和写入。
- `models/conversation.py`、`models/message.py`：数据库映射。

## 完成标准

- 两个不同用户登录后，看不到对方会话和消息。
- 新建会话、发送消息、读取历史可通过 `/docs` 或 curl 完成。
- 重启服务后历史仍存在。
- 路由层没有大段 SQL/业务处理。
