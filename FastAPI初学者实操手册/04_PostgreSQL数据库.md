# 04 PostgreSQL 与用户注册落库

## 做什么

Mac FastAPI 连接 VM PostgreSQL；创建用户表；注册时校验输入、哈希密码并插入数据库。登录从数据库验证密码，再签发 JWT。

## 技术

PostgreSQL、SQLAlchemy 2、psycopg、Alembic、Pydantic、Argon2。

## 安装命令

```bash
source .venv/bin/activate
pip install sqlalchemy alembic 'psycopg[binary]' pydantic-settings
pip freeze > requirements.txt
alembic init alembic
```

本地 `.env` 配 `DATABASE_URL=postgresql+psycopg://用户名:密码@VM_IP:5432/数据库名`。先从 Mac 测通 VM IP/端口。创建 User ORM Model（含唯一用户名、password_hash、时间），配置 Alembic 读取 metadata。

```bash
alembic revision --autogenerate -m "create users"
alembic upgrade head
```

注册 Service：检查重复用户名 → Argon2 哈希 → `db.add(user)` → `db.commit()` → `db.refresh(user)`；响应 Schema 排除 password_hash。登录按用户名读取记录→验证哈希→签发 `sub=user.id` 的 JWT。手动检查：

```bash
docker exec -it <postgres容器名> psql -U <用户> -d <数据库名>
```

在 psql 中 `SELECT id, username, password_hash FROM users;`，应见到新用户且密码是哈希。详细 DB 持久化另见 `../PostgreSQL_Docker持久化/00_现状与目标.md`。
