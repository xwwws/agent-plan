# Agent 参考项目

这是给学习路线配套的可运行参考工程，适合边读 `../FastAPI项目落地路线/`、边对照代码。目标是模块化单体：FastAPI + PostgreSQL/pgvector + Redis + RabbitMQ，Next.js 页面作为聊天客户端，Nginx 为入口。

## 目前包含

- FastAPI 分层：Router → Service → Repository/DB。
- 用户注册、Argon2 密码哈希、JWT 登录和当前用户接口。
- PostgreSQL 持久化用户、会话、消息与后台任务；Alembic 初始迁移。
- OpenAI 兼容模型接口配置、对话流式输出骨架和 Agent 工具循环。
- 可选 LangChain 对照实现（单独安装，不影响默认 Agent）。
- Redis 会话生成锁/短期缓存接口。
- RabbitMQ + Worker 长任务示例。
- pgvector 知识片段 Model、迁移和检索接口骨架。
- Skill Markdown 按需读取；MCP Server 示例入口。
- Docker Compose、Nginx 配置、前端 Next.js 极简登录/聊天 UI。

> 这是学习用起点，模型、邮件、域名和生产密钥需要你自己配置。邮件验证码不包含真实投递，因为它需要 SMTP 邮件服务。Kafka 和微服务仅在计划中学习，本工程不启动它们。
> MCP 提供独立的示例工具服务入口，当前尚未接入 FastAPI Agent 的运行链路；学习到 MCP 阶段再按教程连接。任意 SQL 执行未开放，数据库工具只应实现经过授权、范围受限的查询。

## 目录

```text
backend/       FastAPI、ORM、Agent、Worker、迁移
frontend/      Next.js 学习用 UI
infra/nginx/   Nginx 反代示例
skills/        Agent Skill 文档
compose.yml    本地/VM 开发环境编排
.env.example   配置模板（不含秘密）
```

## 方式 A：Docker Compose 一次启动整套项目（Mac）

1. 安装 Docker Desktop，并在项目根目录执行：

   ```bash
   cp .env.example .env
   # 编辑 .env，生成 JWT_SECRET_KEY： openssl rand -hex 32
   docker compose up -d --build
   ```

2. Compose 会启动 PostgreSQL（含 pgvector）、Redis、RabbitMQ、API、Worker、前端和 Nginx。访问 `http://localhost`；API 文档在 `http://localhost/docs`。第一次构建可能需要几分钟下载镜像和安装前端依赖。

## 方式 B：本机手动启动 API 和前端（学习调试）

先启动依赖服务：

```bash
docker compose up -d db redis rabbitmq
```

手动运行时，`.env` 里的容器服务地址要改为本机映射地址：`DATABASE_URL` 使用 `localhost:15432`，`REDIS_URL` 使用 `localhost:16379`，`RABBITMQ_URL` 使用 `localhost:5673`。这些高位端口避免和本机已有服务冲突。Compose 全容器运行时则保留服务名和容器端口。

然后在项目根目录打开终端，启动 API：

   ```bash
   cd backend
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   alembic upgrade head
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

API 文档在 `http://127.0.0.1:8000/docs`。RabbitMQ 管理界面在 `http://127.0.0.1:15672`（仅本机开发映射）。

需要练习后台队列时，另开终端启动 Worker：

   ```bash
   cd backend && source .venv/bin/activate
   python -m app.worker
   ```

启动前端：

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

   打开 `http://localhost:3000`。

## 账号和模型

注册 `POST /api/v1/auth/register`，登录 `POST /api/v1/auth/login` 后使用 Bearer JWT。模型 API 需配置 `LLM_BASE_URL`、`LLM_API_KEY`、`LLM_MODEL`；未配置时聊天接口会返回明确错误，不会伪造模型回答。

默认 `.env.example` 里的密码和 JWT 密钥只是占位值。开始使用前请改成自己的随机值。这个参考 UI 为方便学习把 JWT 放在浏览器 `localStorage`；正式产品应评估 XSS 风险并采用更稳妥的会话存储方案。

## PostgreSQL 数据持久化

Compose 使用命名卷 `pgdata`，数据保存在 Docker 主机磁盘。**不要运行 `docker compose down -v`**，这会删除数据库卷。备份：

```bash
docker compose exec -T db pg_dump -U agent agent > backup.sql
```

Compose 创建的是这个参考项目自己的 `pgdata` 命名卷，不会连接或迁移你已有的独立 PostgreSQL 容器。要用现有数据库，请先备份，再按 `.env` 中 `DATABASE_URL` 修改连接地址，并确认该实例已安装并启用 pgvector。

## 按计划对照

第 01–06 阶段先学习 API、认证、SQL、聊天、模型；第 07–14 阶段学习循环、工具、框架、Skill、SQL Agent、MCP、pgvector/RAG；第 15–19 阶段学习容器、RabbitMQ、Redis 持久化、部署和微服务演进。**不要为了马上全部启动而跳过阶段**；可先只启动 db 和 API。
