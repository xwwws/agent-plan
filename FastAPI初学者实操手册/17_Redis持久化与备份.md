# 17 Redis 持久化与备份

## 做什么

检查 Docker Redis 是否把 `/data` 放在 VM 本地持久卷；按数据重要性决定是否开启 AOF/RDB；做快照并在测试实例恢复。

## 技术

Docker volume/bind mount、Redis RDB 快照、AOF、`redis-cli`、异机备份。

## 检查命令（在 Redis 所在 VM）

```bash
docker inspect <Redis容器名> --format '{{json .Mounts}}'
docker exec <Redis容器名> redis-cli INFO persistence
docker exec <Redis容器名> redis-cli CONFIG GET dir
docker exec <Redis容器名> redis-cli DBSIZE
```

若 Mounts 没有 Destination `/data`，容器删除时数据可能丢失。缓存和短期锁通常可重建；重要任务状态以 PostgreSQL 为权威，必要时另做 Redis 备份。

Compose 将 `redis_data:/data` 挂载，并按需要配置 `command: ["redis-server", "--appendonly", "yes", "--appendfsync", "everysec"]`。不要公开 6379。快照/迁移完整步骤见 `../Redis_Docker持久化/00_现状与目标.md`。

完成后应确认重启容器数据仍在，并在单独测试 Redis 上完成恢复演练。不要对唯一实例直接 `down -v`。
