# 10 SQL Agent 与数据库工具

## 本阶段结果

掌握 Agent 项目常用的关系型 SQL，能安全地让 Agent 查询当前用户有权访问的数据。SQL Agent 默认只读，不让模型直接执行任意写入语句。

## 必学 SQL

1. `SELECT`、`WHERE`、`ORDER BY`、`LIMIT`：查询、过滤和分页。
2. `INSERT`、`UPDATE`、`DELETE`：写入与修改；应用层校验归属。
3. 主键、外键、唯一约束、非空约束与索引。
4. `JOIN`：关联用户、会话和消息。
5. 聚合：`COUNT`、`SUM`、`GROUP BY`，用于 Agent 统计工具。
6. 事务：一组写操作要么一起成功，要么一起回滚。
7. ORM 与原生 SQL：理解 SQLAlchemy 生成的查询，复杂查询能读懂 SQL。

## SQL Agent 的安全边界

- 首版只允许查询，不接收任意 SQL 写操作。
- 如果模型生成 SQL，使用只读数据库账号；设置查询超时和结果行数上限。
- 限定允许访问的表/视图；不要向模型暴露密码、凭证等列。
- 强制带上当前用户的数据范围条件，最好通过只读视图或后端参数化查询确保隔离。
- 拒绝多语句、DDL、写语句；不要把字符串拼接后直接执行。
- 更安全的入门做法：提供有限业务工具（例如 `count_user_conversations()`），而不是开放任意 SQL。

## 实现两个版本

### 版本 A：业务工具（推荐先做）

建立 `get_my_conversation_stats(user_id)`，由 SQLAlchemy 参数化查询统计当前用户会话数。模型只能调用此工具，不能提供 SQL。

### 版本 B：只读 SQL Agent（学习扩展）

1. 建只读数据库角色，只授予指定 schema/table 的 SELECT。
2. 只给模型必要的表/列说明，不给敏感列。
3. 让模型生成查询草案，后端解析并拒绝非只读语句、未知表、多个语句。
4. 使用只读连接执行，设置 timeout、最大行数和资源限制。
5. 对结果做脱敏/截断，再传回模型。
6. 记录生成 SQL、调用用户、耗时和结果行数，避免记录敏感数据本身。

纯字符串检查不足以构成完整 SQL 安全策略；生产优先采用固定工具/预定义查询。

## 完成标准

- 能读懂会话/消息查询的 JOIN 和用户归属条件。
- Agent 能回答当前用户的数据统计问题。
- 只读角色无法修改或删除数据。
- 越权、超时、大结果查询会被拒绝。

参考：[SQLAlchemy 2.0 Unified Tutorial](https://docs.sqlalchemy.org/en/20/tutorial/)；[LangChain SQL Agent 学习入口](https://docs.langchain.com/oss/python/learn)。
