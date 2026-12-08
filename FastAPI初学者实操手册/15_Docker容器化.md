# 15 Docker 容器化

## 做什么

把 FastAPI 做成镜像，与 PostgreSQL、Redis 用 Compose 在 VM 启动；PostgreSQL 使用持久卷。Redis 用于锁/限流等短期数据，需要保留的数据才配置持久化。

## 技术

Dockerfile、`.dockerignore`、Docker Compose、命名卷、Docker 网络、环境变量。

## 命令

```bash
docker build -t <用户名>/agent-api:0.1.0 .
docker push <用户名>/agent-api:0.1.0
# 在 VM
docker compose config
docker compose pull
docker compose up -d
docker compose ps
docker compose logs --tail=100 api
```

容器间用服务名如 `db:5432`、`redis:6379`；不在 Dockerfile 放密钥。PostgreSQL 现有容器持久化迁移见单独文件夹 `../PostgreSQL_Docker持久化/`。
