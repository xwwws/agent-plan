# 01 检查现有 Redis 容器

在运行 Redis 的 VM 上执行：

```bash
docker ps -a --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}'
docker inspect <Redis容器名> --format '{{json .Mounts}}'
docker inspect <Redis容器名> --format '{{.Config.Image}}'
```

查看 Redis 是否开启 AOF、RDB 文件名和数据目录：

```bash
docker exec -it <Redis容器名> redis-cli INFO persistence
docker exec -it <Redis容器名> redis-cli CONFIG GET dir
docker exec -it <Redis容器名> redis-cli CONFIG GET dbfilename
docker exec -it <Redis容器名> redis-cli CONFIG GET appendonly
docker exec -it <Redis容器名> redis-cli DBSIZE
```

若需要密码认证，给 `redis-cli` 加 `-a` 会把密码暴露在终端历史/进程参数里；优先使用安全的交互认证方式或容器环境受控配置，不要把输出贴到公开位置。

若 `Mounts` 没有映射 Redis 的数据目录（官方镜像通常是 `/data`），容器删除时数据可能一起丢失。先确定哪些 key 有价值，并按下一篇做备份。
