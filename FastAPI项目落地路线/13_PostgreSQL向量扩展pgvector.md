# 13 PostgreSQL 向量扩展：pgvector

## 本阶段结果

在现有 PostgreSQL 中安装并启用 `pgvector` 扩展，理解“扩展已安装”和“数据库已启用”的区别；用 SQL 和 SQLAlchemy 保存/查询 embedding，为下一阶段知识库 RAG 做准备。

## 你需要的是什么

- PostgreSQL 本身仍是关系数据库；向量搜索由 PostgreSQL 扩展 **pgvector** 增加。
- Docker 场景要使用包含 pgvector 的 PostgreSQL 镜像，例如与服务器主版本一致的 `pgvector/pgvector:pg17`。
- 每个要使用向量类型的数据库执行一次 `CREATE EXTENSION vector;`。
- Python 侧用 `pip install pgvector`，SQLAlchemy Model 使用 `VECTOR(dimensions)`。
- 生成 embedding 还需要一个 embedding 模型（本地模型或模型供应商 API）。pgvector 只存储/检索向量，不负责生成向量。

## 详细操作

完整命令、现有 Docker 数据迁移、表与索引、SQLAlchemy、备份验证见 `../PostgreSQL_pgvector操作指南/00_开始前先确认.md`。

阶段操作顺序：

1. 查 PostgreSQL 版本、容器镜像、数据卷与当前数据库；先备份。
2. 若仍用普通 `postgres:17` 镜像，将服务镜像换成同主版本 `pgvector/pgvector:pg17`。不要改 PostgreSQL 主版本，也不要删数据卷。
3. 启动后在目标数据库执行 `CREATE EXTENSION IF NOT EXISTS vector;`。
4. 用 `SELECT extversion FROM pg_extension WHERE extname='vector';` 验证。
5. 用低维测试表练习插入向量和 `<=>` 相似度查询。
6. 再用 Alembic 创建真实 embedding 列，Python 安装 pgvector 并接入 SQLAlchemy。
7. 先用精确搜索验证；数据量/延迟确有需要，再创建 HNSW 索引。

## 重要边界

- 这是数据库服务端扩展，不是把 PostgreSQL “变成另一个数据库”。常规用户、消息和业务关系数据仍用普通列/关系表。
- 不要因为安装 pgvector 就立即给每张表加向量列。只有需要语义搜索的内容才保存 embedding。
- 向量维度必须与 embedding 模型输出一致；换维度/模型时要设计迁移和重算。
- 现有数据库没挂持久卷时，不要直接换容器或删除旧容器。先按独立 PostgreSQL 持久化教程做 `pg_dump` 和恢复迁移。

## 完成标准

- 能区分 Docker 镜像包含扩展与某个数据库执行 `CREATE EXTENSION`。
- `vector` extension 可查到版本。
- 可插入 3 条测试向量，并按 cosine distance 得到预期最近记录。
- Python/SQLAlchemy 能读写 `VECTOR(dim)`。
- 备份恢复到测试数据库后，扩展、向量列和记录都能正常使用。
