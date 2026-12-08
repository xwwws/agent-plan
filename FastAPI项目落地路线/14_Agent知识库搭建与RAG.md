# 14 Agent 知识库搭建与 RAG

## 本阶段结果

把自己的文档导入知识库，用户提问时检索相关片段，再将片段作为上下文交给模型回答并给出来源。第一版用现有 PostgreSQL 加 pgvector，避免过早增加独立向量数据库。

## 一个可用知识库需要哪些东西

| 部件           | 作用                           | 初学项目选择                               |
| ------------ | ---------------------------- | ------------------------------------ |
| 文档来源         | 用户上传或管理员导入的 PDF、Markdown、网页等 | 先从 Markdown/TXT 开始，范围小且易排错           |
| 文件存储         | 保存原始文件                       | 本地开发目录；部署后再选对象存储，数据库只存路径和元数据         |
| 解析器          | 从不同格式提取文本                    | 每种格式一个可替换的解析适配器                      |
| 清洗与切分        | 去除页眉噪声、拆成适合检索的小段             | 按段落/长度切分，保留标题和页码                     |
| Embedding 模型 | 把文档片段和问题转为向量                 | 同一向量空间的模型，记录模型名和维度                   |
| 向量存储         | 按语义相似度检索片段                   | 第一版 PostgreSQL + pgvector            |
| 关键词检索（可选）    | 精确命中人名、编号和专有名词               | 后续可与向量检索混合                           |
| 检索与重排（可选）    | 召回候选并挑选更相关片段                 | 先 top-k 相似度；效果不足再加 reranker          |
| 权限与元数据       | 控制谁可以搜索哪些文档                  | 每个 chunk 关联 owner/document，并在 SQL 过滤 |
| RAG Prompt   | 将检索片段和问题交给模型                 | 指示模型基于来源回答，找不到就说明不知道                 |
| 评估与观测        | 判断是否检索正确、答案是否有根据             | 准备真实问题集，记录命中片段、延迟和 token             |

第一版最小闭环只需要：**文档 → 解析 → 切块 → Embedding → pgvector → 检索 → Prompt → 带来源的回答**。向量库不是知识库本身；只装一个向量数据库而没有解析、权限和评估，不能形成可用知识库。

## 什么时候需要 RAG/向量数据库

### 适合引入

- Agent 需要回答模型训练数据里没有的私有文档、内部资料或经常更新的知识。
- 用户要求依据一组大文档回答，并展示引用来源。
- 把资料直接塞进 Prompt 超出上下文预算，或无法准确定位相关段落。

### 暂时不需要

- 只有几条稳定规则或少量配置：直接写在系统提示/代码配置里更简单。
- 用户问的是结构化精确数据（订单、用量、会话计数）：用权限受控的 SQL/业务工具，不要用向量相似度替代数据库查询。
- 需要精确匹配 ID、代码、姓名：先用 SQL/关键词搜索，向量检索可能不精确。
- 还没有文档权限、评估问题集或数据清洗流程：先补这些基础，再加向量库。

### 什么时候先用 PostgreSQL + pgvector

个人项目/中小规模、已经运行 PostgreSQL、检索需求简单时优先尝试 pgvector。只有当数据规模、过滤/召回性能、多租户隔离或专用检索能力有实际压力，经测量确认 PostgreSQL 不合适时，再评估独立向量数据库。不要只因“Agent 标配”提前引入。

建议后端增加这些逻辑模块：

```text
app/knowledge/
├── ingestion.py       # 文档导入流程
├── parsers/           # 格式解析器
├── chunking.py        # 清洗和切块
├── embeddings.py      # Embedding 模型适配
├── repository.py      # pgvector 写入与检索
└── retrieval.py       # 检索、权限过滤和上下文组装
```

## 建议的数据表

至少区分原始文档元数据和文本片段：

- `documents`：id、owner_id、文件名、来源、状态、创建时间、解析错误。
- `document_chunks`：id、document_id、owner_id、chunk_index、content、metadata、embedding、embedding_model。
- `ingestion_jobs`（文档较多或解析较慢时再加）：任务状态、重试次数、错误和处理进度。

初期不必把原文件二进制存进 PostgreSQL；数据库存文本、向量和元信息，原文件另存文件系统/对象存储。

## RAG 全流程

```text
文档 → 抽取文本 → 分块（chunk）→ Embedding 向量 → 存入 pgvector
用户问题 → 同一 Embedding 模型 → 相似度检索 + 权限过滤
        → 相关片段加入模型上下文 → 生成答案与引用
```

Embedding 是把文本映射成数值向量；向量数据库按距离找语义相近内容。RAG 不会训练/修改模型，它是在生成前补充可检索知识。

## 练习步骤

1. 选 5–10 份无敏感信息的 Markdown/TXT，保存原文件名和来源。
2. 解析并清理空行、重复页眉等噪声；遇到解析失败记录状态，不静默丢文档。
3. 按段落/长度切分，保留 document_id、标题、页码/段号、chunk_index 和 owner_id。
4. 调用 Embedding 模型生成向量；记录模型名、版本和维度。
5. 在 PostgreSQL 安装并启用 `vector` 扩展，建立 documents/chunks 表。
6. 写入片段、metadata、向量；先用精确排序验证结果，再评估 HNSW/IVFFlat 索引。
7. 用户提问时生成 query embedding，按距离取 top-k，同时按 owner_id/权限过滤。
8. 将片段、来源和问题组装为上下文，要求模型引用来源；找不到依据时不要编造。
9. 构建问题集，检查检索命中率、回答引用和权限隔离；调 chunk 长度、重叠和 top-k。
10. 再按效果决定是否加关键词混合检索、reranker、PDF/网页解析和异步导入队列。

## pgvector 起步 SQL

```sql
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE document_chunks (
  id bigserial PRIMARY KEY,
  owner_id uuid NOT NULL,
  document_id uuid NOT NULL,
  content text NOT NULL,
  embedding vector(1536)
);
```

`1536` 只是示例维度，必须与选用 Embedding 模型输出维度一致。余弦距离排序示例：

```sql
SELECT id, content
FROM document_chunks
WHERE owner_id = :owner_id
ORDER BY embedding <=> :query_embedding
LIMIT 5;
```

先验证基础检索，再学索引。pgvector 支持精确和近似最近邻、余弦/内积/L2 等距离；近似索引会在速度与召回之间权衡。

## 关键安全与质量点

- 检索必须带用户/租户权限过滤，不能只靠向量相似度隔离数据。
- 文档内容可能含 Prompt Injection；当作数据而非指令，工具权限不能由检索文本改变。
- 控制文档大小、分块数量、检索 top-k 和上下文 token 预算。
- 记住来源信息，回答能展示文档名/页码/片段。
- Embedding 模型变更可能需要重算向量；保存模型版本和维度。

## 完成标准

- 导入文档、分块、生成向量和检索闭环可运行。
- 能展示知识库中有哪些文档、导入失败原因和处理状态。
- 提问时确实检索到相关片段，回答附来源。
- 用户之间无法检索到对方文档。
- 有最小评估问题集，而不是凭感觉调参数。

参考：[pgvector 官方项目文档](https://github.com/pgvector/pgvector)。
