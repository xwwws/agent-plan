# 15 Docker 容器化

## 本阶段结果

在 Linux VM 上用 Docker Compose 启动 PostgreSQL、Redis 和 FastAPI。代码变成带版本号的镜像，PostgreSQL 数据由卷持久保存。

## FastAPI Dockerfile 核心

在后端项目根目录创建 `Dockerfile`：

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

创建 `.dockerignore`，至少排除 `.git`、`.venv`、`__pycache__`、`.env`、测试缓存。生产密钥只通过运行时环境变量传入。

## Compose 服务关系

Compose 至少包含：

- `api`：FastAPI 镜像；加入内部网络；不直接暴露公网。
- `db`：PostgreSQL；挂载命名卷；生产不映射 5432 到公网。
- `redis`：用于 Agent 会话锁、限流或短期缓存；生产不映射 6379 到公网。需要持久保存的业务结果仍写 PostgreSQL。
- `web`：后续加入 Next.js，绑定本机或内部网络供 Nginx 转发。

容器之间使用服务名：数据库地址类似 `postgresql+psycopg://...@db:5432/agent`，Redis 地址类似 `redis://redis:6379/0`。不要在容器内写 `localhost` 指向另一个容器。

## 部署命令

```bash
docker compose config
docker compose pull
docker compose up -d
docker compose ps
docker compose logs -f api
```

先在 Mac 构建并验证镜像能在 VM CPU 架构上运行，再传镜像仓库或离线包。数据库服务与应用服务更新分开操作；更新应用时不要运行会删除卷的 `down -v`。

## 完成标准

- VM 重启后服务自动恢复。
- API 容器通过 Docker 网络连接数据库。
- 数据库卷在容器重建后数据仍在。
- 密钥不在镜像、Git 或公开端口中。
