# 14 Agent 知识库搭建与 RAG

## 做什么

把少量 Markdown/TXT 导入知识库，解析、切块、生成 embedding、存 pgvector；提问时检索片段并生成带来源答案。

## 技术

文档解析、chunking、Embedding API、PostgreSQL pgvector、相似度检索、权限过滤、引用评估。

## 命令

```bash
# 进入 PostgreSQL
docker exec -it <postgres容器名> psql -U <用户> -d <数据库名>
```

在数据库执行 `CREATE EXTENSION IF NOT EXISTS vector;`。Embedding 模型需先选定，表中 `vector(n)` 的 n 必须和模型输出维度一致。先精确检索再加 HNSW 索引；查询必须过滤当前用户文档。
