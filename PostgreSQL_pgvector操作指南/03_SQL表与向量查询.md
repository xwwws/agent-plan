# 03 SQL 表、插入向量与相似度查询

## A. 创建教学表

先用 3 维数值练习；这不是模型 embedding：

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
```

## B. 最近邻查询

```sql
SELECT id, content,
       embedding <=> '[1,0,0]'::vector AS cosine_distance
FROM vector_demo
ORDER BY embedding <=> '[1,0,0]'::vector
LIMIT 2;
```

`<=>` 是 cosine distance，值越小表示越相近。其他常见运算符：`<->` L2 距离；`<#>` 负内积。相似度和距离不要混淆。

## C. 知识库表的起步结构

```sql
CREATE TABLE document_chunks (
    id bigserial PRIMARY KEY,
    owner_id uuid NOT NULL,
    document_id uuid NOT NULL,
    chunk_index integer NOT NULL,
    content text NOT NULL,
    metadata jsonb NOT NULL DEFAULT '{}',
    embedding vector(1536) NOT NULL,
    embedding_model text NOT NULL
);

CREATE INDEX document_chunks_owner_idx ON document_chunks(owner_id);
```

`1536` 只是示例；必须替换成你所选 Embedding 模型输出的维度。`owner_id` 必须参与查询权限过滤，避免用户搜到别人的文档。

```sql
SELECT document_id, chunk_index, content,
       embedding <=> :query_embedding AS distance
FROM document_chunks
WHERE owner_id = :current_user_id
ORDER BY embedding <=> :query_embedding
LIMIT 5;
```

## D. 区分安装与业务数据迁移

执行 `CREATE EXTENSION` 后，新的 `vector` 类型可用于 schema。正式表不要手工随意改；通过 Alembic 建表/加列，向量维度变化也需要版本化迁移和重新生成数据。
