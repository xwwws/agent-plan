# 17 Redis 持久化与备份

## 本阶段结果

检查 Docker Redis 是否把数据映射到 VM 本地卷；根据数据用途启用 AOF/RDB；练习生成备份和恢复验证。Redis 若只保存可重建缓存/短期锁，可不备份这些 key；不可丢的任务或会话状态应优先存 PostgreSQL，Redis 备份作为额外保护。

## Redis 数据用途判断

- 缓存、限流计数、带 TTL 的分布式锁：通常可重建，不需要定期备份。
- 可重试任务队列：要确认丢失后如何重建，关键任务在 PostgreSQL 保存权威记录。
- 不可丢的队列/状态：启用 AOF，配置 Docker 数据卷和异机备份。

## 具体步骤

1. 用 `docker inspect <容器名>` 检查 `/data` 是否挂卷；查看 `INFO persistence` 检查 AOF/RDB 状态。
2. 若没有挂卷，先导出当前 Redis 快照，保留原容器。
3. 在 Compose 中将 Redis 数据目录挂命名卷到 `/data`，按需要启用 AOF：`redis-server --appendonly yes --appendfsync everysec`。
4. 不要把 6379 公开到公网；同一 Compose 网络通过 `redis:6379` 访问。
5. 用 `redis-cli --rdb` 生成 RDB 快照，复制到 VM 外安全位置。
6. 在独立测试容器/卷上演练恢复，不覆盖正在使用的实例。
7. 检查重启后 key 是否仍在，并验证应用连接。

## 完成标准

- 知道 Redis 的 key 分别属于缓存、短期锁还是需要恢复的数据。
- Redis 数据目录挂在本地持久卷；应用重启后所需数据仍可用。
- 有适用的数据备份策略，至少在测试实例完成一次恢复。
- 备份文件不只保存在 Redis 所在的同一块磁盘。

## 操作手册

逐条命令和迁移步骤见 `../Redis_Docker持久化/00_现状与目标.md`。
