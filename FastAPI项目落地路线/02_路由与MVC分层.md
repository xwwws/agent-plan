# 02 路由与 MVC 分层

## 本阶段结果

项目从单文件增长为按业务分层的 FastAPI 单体。访问路径保持明确，路由只接 HTTP，业务规则进入 Service，数据库操作以后进入 Repository。

## 1. 认识 FastAPI 路由

路由由 HTTP 方法和路径组成。例如 `GET /api/v1/health` 查询状态，`POST /api/v1/users` 创建用户。路径参数标识资源，查询参数用于筛选/分页，请求体承载 JSON。

建议接口形状：

```text
GET    /api/v1/health
POST   /api/v1/auth/register
POST   /api/v1/auth/login
GET    /api/v1/users/me
GET    /api/v1/conversations
POST   /api/v1/conversations
GET    /api/v1/conversations/{conversation_id}/messages
POST   /api/v1/conversations/{conversation_id}/messages
```

## 2. 建立目录

```text
app/
├── main.py
├── api/
│   ├── router.py
│   └── routes/
│       ├── health.py
│       └── users.py
├── schemas/
├── services/
├── repositories/
├── models/
└── core/
```

## 3. 拆分 APIRouter

`app/api/routes/health.py`：

```python
from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health")
def health():
    return {"status": "ok"}
```

`app/api/router.py`：

```python
from fastapi import APIRouter
from app.api.routes import health

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(health.router)
```

`app/main.py`：

```python
from fastapi import FastAPI
from app.api.router import api_router

app = FastAPI(title="Agent API")
app.include_router(api_router)
```

运行后检查 `http://127.0.0.1:8000/api/v1/health`。

## 4. MVC 在 API 项目里的对应

FastAPI 不强制 MVC。JSON API 没有传统网页模板 View，可采用这种分层：

| 职责 | 负责什么 |
|---|---|
| Router/Controller | 接收请求、参数校验、身份依赖、调用业务、返回响应 |
| Schema（View/DTO 边界） | 定义请求与响应 JSON，控制字段暴露 |
| Service | 业务规则和用例流程 |
| Repository | 数据查询和持久化细节 |
| Model | ORM 数据库表映射 |

请求流向：`Router → Service → Repository → Model/Database`，返回时用 Schema 输出。简单健康检查不需要 Service 和 Repository；开始接数据库和复杂业务时再逐层增加。

## 完成标准

- `main.py` 不再承载所有路由。
- 新建一个功能路由文件，并能通过 `include_router()` 挂载。
- 能说明 Router、Service、Repository 各自负责什么。

## 下一阶段

实现登录并返回 JWT。为了学习顺序，先用临时测试账号演示 Token 签发；不要把临时账号当作真实用户系统。真实账号存储在第 4 阶段接入 PostgreSQL 后完成。
