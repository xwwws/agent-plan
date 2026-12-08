# 04 Python 与 SQLAlchemy 接入

## A. 安装 Python 包

在 Mac 的 FastAPI 项目中执行：

```bash
cd /你的路径/agent-server
source .venv/bin/activate
pip install pgvector
pip freeze > requirements.txt
```

`pgvector` Python 包让 SQLAlchemy 认识 `VECTOR` 类型/操作符；数据库服务端仍需先安装 pgvector 镜像并 `CREATE EXTENSION vector`。

## B. ORM Model

假设 embedding 模型输出 1536 维，Model 示意：

```python
from sqlalchemy import BigInteger, Text
from sqlalchemy.orm import Mapped, mapped_column
from pgvector.sqlalchemy import VECTOR

class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(VECTOR(1536), nullable=False)
```

真实项目还需 owner_id、document_id、metadata、embedding_model 等列。SQLAlchemy Model 增加后生成 Alembic migration：

```bash
alembic revision --autogenerate -m "add document chunks"
alembic upgrade head
```

检查迁移脚本是否包含目标 vector 列，不要未经检查就直接应用自动生成脚本。

## C. 写入和查询

写入时 `embedding` 是 float 列表，长度必须等于 VECTOR 维度。用数据库 Session 正常 `add/commit`；查询用 pgvector SQLAlchemy comparator，例如 `DocumentChunk.embedding.cosine_distance(query_vector)`，再 `.order_by(...).limit(5)`。

Embedding 调用应封装在独立 `EmbeddingService`，不要放在 SQLAlchemy Model 中。不要在模型层写死某一个供应商；记录模型名与维度，方便后续重算。

## D. 常见错误

- `type "vector" does not exist`：目标数据库未 `CREATE EXTENSION vector`，或容器镜像不含扩展。
- `expected X dimensions, not Y`：模型输出维度和 `VECTOR(X)` 不匹配。
- SQLAlchemy 不识别 VECTOR：确认 Python `pgvector` 包装在正确 venv 中安装。
- Docker 容器连不上数据库：使用 Compose 服务名；不能在 API 容器里用 `localhost` 指 DB。
