# 01 检查并备份现有 PostgreSQL

## A. 找出容器和版本

在运行数据库的 Linux VM 执行：

```bash
docker ps -a --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
docker inspect <PG容器名> --format '{{json .Mounts}}'
docker inspect <PG容器名> --format '{{.Config.Image}}'
docker exec <PG容器名> psql -U <PG用户> -d <数据库名> -c 'SHOW server_version;'
```

记录 PostgreSQL 主版本（例如 17）、数据库名、用户以及 Mounts 中的 Destination。正常 PG 数据目录通常为 `/var/lib/postgresql/data`。

## B. 先创建逻辑备份

将 `<...>` 换成真实值，备份文件不要提交 Git：

```bash
mkdir -p "$HOME/pg-backup"
docker exec <PG容器名> pg_dump -U <PG用户> -d <数据库名> \
  > "$HOME/pg-backup/before-pgvector-$(date +%F-%H%M).sql"
ls -lh "$HOME"/pg-backup/*.sql
```

如容器只允许环境变量用户，可用：

```bash
docker exec <PG容器名> sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB"' \
  > "$HOME/pg-backup/before-pgvector-$(date +%F-%H%M).sql"
```

确认文件大小非零，并将副本复制到 VM 之外。对重要库先在测试库恢复一次。

## C. 判断采用哪种改造路径

- Mounts 已将持久化卷/目录映射到 `/var/lib/postgresql/data`：可停机后用相同 PG 主版本的 pgvector 镜像挂回同一数据卷。
- Mounts 没有数据目录挂载：当前数据可能仅在容器可写层。使用 pg_dump 在新建持久卷的 pgvector 容器恢复，保留旧容器直到验证完成。
- 目标镜像的 PostgreSQL 主版本必须与当前数据库数据目录一致。`pg17` 数据目录不能直接给 `pg18` 使用；主版本升级需要另行迁移计划。

永远不要只换成不同主版本镜像并挂载旧数据目录试运气。
