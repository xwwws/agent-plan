# 02 路由与 MVC 分层

## 做什么

把路由拆到独立文件，建立 API Router、Schema、Service 等目录。

## 技术

FastAPI `APIRouter`、Pydantic Schema、MVC 思路的 Router → Service → Repository 分层。

## 命令

```bash
mkdir -p app/api/routes app/schemas app/services app/repositories app/models app/core
touch app/api/__init__.py app/api/router.py app/api/routes/__init__.py app/api/routes/health.py
uvicorn app.main:app --reload --port 8000
```

按路线文件把 health 路由挂到 `api_router`，再由 `main.py` 的 `include_router()` 加入。打开 `/docs` 检查路径是否带 `/api/v1`。
