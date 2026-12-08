# 13 PostgreSQL 向量扩展：pgvector

## 做什么

给现有 PostgreSQL 增加 pgvector 扩展能力，启用 `vector` 类型，用几条测试数据练习相似度查询，之后在 FastAPI/SQLAlchemy 中使用。

## 技术

PostgreSQL extension、pgvector Docker 镜像、`CREATE EXTENSION`、SQLAlchemy `VECTOR` 类型、cosine distance。

## 第一步：确认版本和持久卷

在运行 PostgreSQL 的 VM 执行：

```bash
docker ps --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}'
docker inspect <PG容器名> --format '{{json .Mounts}}'
docker exec <PG容器名> psql -U <用户> -d <数据库> -c 'SHOW server_version;'
```

必须先确认 PostgreSQL 主版本和 `/var/lib/postgresql/data` 是否挂载。详细的现有容器备份迁移看 `../PostgreSQL_pgvector操作指南/00_开始前先确认.md`。不要直接删除当前容器。

## 第二步：使用带扩展的同版本镜像

如果服务器是 PostgreSQL 17，Compose 中将 `image: postgres:17` 换为：

```yaml
image: pgvector/pgvector:pg17
```

先备份数据库，再拉镜像并更新容器：

```bash
docker pull pgvector/pgvector:pg17
docker compose up -d db
docker compose logs --tail=80 db
```

如果当前是 `docker run` 且没有持久卷，先做 pg_dump 并恢复到带卷的新容器，不能只换 image 后删旧容器。

## 第三步：启用扩展并验证

```bash
docker exec -it <PG容器名> psql -U <用户> -d <数据库>
```

在 `psql` 提示符中输入：

```sql
CREATE EXTENSION IF NOT EXISTS vector;
SELECT extversion FROM pg_extension WHERE extname = 'vector';
```

退出 `psql` 输入 `\q`。注意：扩展需在每个要使用它的数据库中各启用一次。

## 第四步：SQL 测试向量

在同一个目标数据库中运行：

```sql
CREATE TABLE vector_demo (
  id bigserial PRIMARY KEY,
  content text NOT NULL,
  embedding vector(3) NOT NULL
);

INSERT INTO vector_demo (content, embedding) VALUES
  ('苹果水果', '[1,0,0]'),
  ('香蕉水果', '[0.9,0.1,0]'),
  ('汽车', '[0,0,1]');

SELECT content, embedding <=> '[1,0,0]'::vector AS cosine_distance
FROM vector_demo
ORDER BY embedding <=> '[1,0,0]'::vector
LIMIT 2;
```

预期“苹果水果”“香蕉水果”排在前面。此 3 维向量只是演示；真实 embedding 由模型生成，不能手工编造。

## 第五步：Python/SQLAlchemy 接入

```bash
source .venv/bin/activate
pip install pgvector
pip freeze > requirements.txt
```

SQLAlchemy Model 加上 `from pgvector.sqlalchemy import VECTOR` 和 `embedding = mapped_column(VECTOR(实际维度))`。用 Alembic 迁移加列；维度以 embedding 模型实际输出为准。详细模型/查询示例见独立指南。

## 完成标准

- 版本、挂载和备份信息已确认。
- 扩展可查到版本，SQL 测试查询排序正确。
- 明白向量维度来自 embedding 模型；pgvector 本身不生成 embedding。
- 真实数据操作前已有备份和恢复方案。

完整逐步操作、旧容器迁移和排错见 `../PostgreSQL_pgvector操作指南/00_开始前先确认.md`。
