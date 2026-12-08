# 04 PostgreSQL 数据库

## 本阶段结果

FastAPI 能连接 PostgreSQL；通过 SQLAlchemy Model 和 Alembic Migration 管理表；将第 3 阶段临时登录改为真实数据库用户。开发期 Mac 可连 VM 上受限开放的 PostgreSQL；容器部署时 API 用 Docker 服务名连接数据库。

## 1. 安装依赖

```bash
source .venv/bin/activate
pip install sqlalchemy alembic 'psycopg[binary]' pydantic-settings
pip freeze > requirements.txt
```

## 2. 配置连接信息

本地 `.env`：

```env
DATABASE_URL=postgresql+psycopg://agent:替换密码@VM_IP:5432/agent
```

`VM_IP` 是开发机能访问的 VM 地址。密码若含特殊字符需 URL 编码。`.env` 加入 `.gitignore`，生产不公开数据库端口。

## 3. 建立数据库 Session 依赖

新增 `app/db/session.py`：配置 SQLAlchemy Engine、Session 工厂和 `get_db()` 依赖。每个请求获得自己的 Session，用完关闭；不要把 Session 做成全局共享对象。

## 4. 创建用户表与迁移

1. 定义 SQLAlchemy `User` 模型，包含 id、username/email、password_hash、created_at。
2. 初始化 Alembic，让迁移能导入项目的 `Base.metadata`。
3. 生成初始迁移并执行 `alembic upgrade head`。
4. 检查 VM PostgreSQL 中表结构确已建立。

不要用 `create_all()` 代替项目迁移。Alembic 迁移脚本要进入 Git。

## 5. 将 JWT 登录接到真实用户

- 注册接口检查用户名是否重复，并对密码做 Argon2 哈希后入库。
- 登录接口从数据库读取用户并验证哈希。
- JWT 的 `sub` 设置为数据库用户 ID。
- 当前用户依赖按 `sub` 查询用户；用户不存在或失效则返回 401。
- 确保响应 Schema 永远不包含 `password_hash`。

## 完成标准

- Mac 后端能连 PostgreSQL。
- 重启 API 后，已注册用户仍存在。
- 可从迁移重建空数据库。
- JWT 与真实数据库用户关联，错误用户不能访问数据。

参考：[FastAPI SQL 数据库教程](https://fastapi.tiangolo.com/tutorial/sql-databases/)
