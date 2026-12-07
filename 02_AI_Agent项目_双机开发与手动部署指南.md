# AI Agent 项目：双机开发与手动部署指南

这份指南基于现有提示词：Mac 开发 Python 后端，Windows 开发 Next.js 前端并构建镜像，Linux 虚拟机运行生产服务。目标是先理解各部分如何通信，再按步骤搭出可学习、可更新的基础架构。

## 0. 先认识整体架构

- **Next.js**：网页和前端服务。开发时在 Windows 运行；上线后运行在 Linux 的 Docker 容器中。
- **FastAPI**：Python API 服务。开发时在 Mac 运行；上线后运行在 Linux 的 Docker 容器中。
- **PostgreSQL**：保存用户、会话、任务等结构化数据。
- **Redis**：缓存、短期状态、限流等。初期可以先不做复杂队列。
- **Docker 镜像**：应用的可搬运包装，包含代码和运行环境。镜像应带版本标签。
- **容器**：镜像启动后的运行实例。
- **数据卷（volume）**：数据库数据的持久存放位置。删除容器不应删除数据卷。

初学阶段，先让 API 能读写数据库，再做网页调用 API，最后再增加 Agent 的模型调用、工具和记忆。不要一开始就加入向量库、消息队列和 Kubernetes。

## 1. 环境网络拓扑

```text
开发阶段
Windows 浏览器 ──网页──> Next.js（Windows，localhost:3000）
                                  │ /api/* 代理
                                  ▼
                           FastAPI（Mac，Mac_IP:8000）
                                  │
                                  ▼
                     PostgreSQL（Linux VM，VM_IP:5432）
                     Redis（Linux VM，VM_IP:6379）

部署阶段
Windows Docker ──构建/推送镜像──> Docker Hub（或镜像 tar 包）
                                         │ 拉取
                                         ▼
Linux VM：Docker 网络
  ├── Next.js 容器（对外发布 3000）──> FastAPI 容器（内部 8000）
  ├── FastAPI 容器 ──内部网络──> PostgreSQL（内部 5432）
  └── FastAPI 容器 ──内部网络──> Redis（内部 6379）
```

`Mac_IP`、`VM_IP` 是两台机器在彼此可达网络上的地址，不要照抄示例 IP。用 `ipconfig`（Windows）、`ip addr`（Linux）、`ifconfig` 或系统网络设置（Mac）查看地址。虚拟机若使用 NAT，宿主机能否访问 VM 服务取决于虚拟机端口转发；若使用桥接，VM 通常有局域网地址，但还要检查防火墙。

端口的两种含义：`VM_IP:5432` 是从 Mac/Windows 访问 Linux VM 时使用的主机端口；容器之间使用 Docker 服务名和容器端口，例如 `db:5432`。生产环境不需要把数据库端口暴露给整个网络，尽量只让应用容器通过 Docker 内部网络连接数据库。

开发调试时可临时发布数据库端口，并用防火墙限制来源。不要把 PostgreSQL 或 Redis 端口直接开放到公网。正式部署建议数据库只加入内部 Docker 网络；若确需从 Mac 管理，使用 SSH 隧道或受限的 VM 端口转发。

## 2. 日常开发联调

### 2.1 Mac 后端连接 Linux VM 的 PostgreSQL

在 Linux VM 的 Compose 开发配置中给数据库发布端口，例如：

```yaml
services:
  db:
    image: postgres:16
    environment:
      POSTGRES_DB: agent
      POSTGRES_USER: agent
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
    ports:
      - "5432:5432" # 仅在可信开发网络中开放；生产建议删除
    volumes:
      - postgres_data:/var/lib/postgresql/data
volumes:
  postgres_data:
```

在 VM 的 `.env` 里设置强密码。确认 VM 防火墙只允许可信开发设备访问 5432。Mac 上后端 `.env` 可写：

```env
DATABASE_URL=postgresql+psycopg://agent:替换为密码@VM_IP:5432/agent
REDIS_URL=redis://VM_IP:6379/0
```

把 `VM_IP` 换成真实地址。密码中若有 `@`、`/` 等特殊字符，需要 URL 编码，或使用分字段配置避免连接串解析问题。FastAPI 启动后先用一个简单健康检查确认服务可用；再用数据库客户端验证 Mac 到 VM 的连通性。连不上时依次检查：IP 是否可达、VM 端口是否发布、Linux 防火墙、虚拟机 NAT/桥接设置、数据库是否监听。

### 2.2 Windows Next.js 代理到 Mac 后端

开发时浏览器访问 Next.js 的同源地址 `http://localhost:3000`，Next.js 服务器端把 `/api/*` 转发给 Mac。这样浏览器通常不需要直接访问 Mac，也可减少跨域配置。Next.js 配置示例（`next.config.js`）：

```js
const backend = process.env.BACKEND_URL || "http://MAC_IP:8000";

/** @type {import('next').NextConfig} */
const nextConfig = {
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${backend}/:path*` }];
  },
};

module.exports = nextConfig;
```

在 Windows 启动 Next.js 前设置 `BACKEND_URL=http://Mac实际IP:8000`。PowerShell 示例：

```powershell
$env:BACKEND_URL = "http://192.168.1.20:8000"
npm run dev
```

Mac 的 FastAPI 要监听 `0.0.0.0:8000`，并允许 Windows 到该端口的局域网访问；只监听 `127.0.0.1` 时，其他机器无法连接。不要让 Next.js 代理数据库请求：浏览器/前端只调用 API，只有后端访问 PostgreSQL 和 Redis。上线时代理目标应改为 Docker 网络里的服务名，例如 `http://api:8000`，不可使用开发机 IP。

## 3. Windows 构建应用镜像

先把代码放入 Git 仓库，确认 `.env`、密钥、数据库数据目录没有被提交或复制进镜像。用 `.dockerignore` 排除 `.git`、`node_modules`、`.env*`、虚拟环境、缓存和本地构建产物。

### 3.1 FastAPI Dockerfile 核心示例

```dockerfile
FROM python:3.12-slim AS build
WORKDIR /build
COPY requirements.txt .
RUN pip install --prefix=/install --no-cache-dir -r requirements.txt

FROM python:3.12-slim AS runtime
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY --from=build /install /usr/local
COPY . .
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

把 `app.main:app` 改成项目实际模块路径。依赖应固定版本。数据库连接等运行配置在服务器环境变量中注入，不要烘焙进镜像。

### 3.2 Next.js Dockerfile 核心示例

建议在 Next.js 项目启用 `output: "standalone"`，并使用多阶段构建：

```dockerfile
FROM node:22-alpine AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

FROM node:22-alpine AS build
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
RUN npm run build

FROM node:22-alpine AS runtime
WORKDIR /app
ENV NODE_ENV=production
COPY --from=build /app/public ./public
COPY --from=build /app/.next/standalone ./
COPY --from=build /app/.next/static ./.next/static
EXPOSE 3000
CMD ["node", "server.js"]
```

若没有 `public` 目录，按项目实际情况调整复制指令。`NEXT_PUBLIC_*` 变量通常会在构建时写入浏览器代码，不应放秘密；后端地址优先由服务器端代理配置提供。

### 3.3 打标签并推送 Docker Hub

以下在 Windows PowerShell 执行，先替换 Docker Hub 用户名、仓库名和版本号：

```powershell
docker login
docker build -t 用户名/agent-api:0.1.0 .\backend
docker push 用户名/agent-api:0.1.0

docker build -t 用户名/agent-web:0.1.0 .\frontend
docker push 用户名/agent-web:0.1.0
```

命令的构建目录要对应 Dockerfile 所在项目目录。每次发布使用新的版本号，如 `0.1.1`，不要只依赖会被覆盖的 `latest`。Linux VM 要能访问 Docker Hub，并有拉取私有仓库镜像的凭证。无网络时可在 Windows 用 `docker save` 导出、传输后在 Linux 用 `docker load` 导入，但要确保镜像架构与 VM 的 CPU 架构兼容；必要时使用 `docker buildx` 指定目标平台。

## 4. Linux 服务端部署与应用更新

推荐拆成两个 Compose 项目：`infra` 管 PostgreSQL/Redis，`app` 管 API/Web。它们共享一个预先创建的 Docker 网络。这样更新应用时命令只操作 `app` 项目；数据库卷由 `infra` 管理。

首次在 Linux VM 创建网络：

```bash
docker network create agent-net
```

基础服务 `infra/compose.yml` 示例：

```yaml
services:
  db:
    image: postgres:16
    restart: unless-stopped
    env_file: .env
    volumes:
      - postgres_data:/var/lib/postgresql/data
    networks: [agent-net]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $$POSTGRES_USER -d $$POSTGRES_DB"]
      interval: 10s
      timeout: 5s
      retries: 5
  redis:
    image: redis:7-alpine
    restart: unless-stopped
    command: ["redis-server", "--appendonly", "yes"]
    volumes:
      - redis_data:/data
    networks: [agent-net]
volumes:
  postgres_data:
  redis_data:
networks:
  agent-net:
    external: true
```

应用 `app/compose.yml` 示例：

```yaml
services:
  api:
    image: ${DOCKER_USER}/agent-api:${API_VERSION}
    restart: unless-stopped
    env_file: .env
    environment:
      DATABASE_URL: postgresql+psycopg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}
      REDIS_URL: redis://redis:6379/0
    networks: [agent-net]
  web:
    image: ${DOCKER_USER}/agent-web:${WEB_VERSION}
    restart: unless-stopped
    environment:
      BACKEND_URL: http://api:8000
    ports:
      - "3000:3000"
    depends_on: [api]
    networks: [agent-net]
networks:
  agent-net:
    external: true
```

服务器 `.env` 示例（权限设为仅管理员可读，例如 `chmod 600 .env`）：

```env
DOCKER_USER=你的DockerHub用户名
API_VERSION=0.1.0
WEB_VERSION=0.1.0
POSTGRES_DB=agent
POSTGRES_USER=agent
POSTGRES_PASSWORD=替换成强密码
```

生产密钥不要提交到 Git，也不要写入 Dockerfile。连接串密码含特殊字符时要正确 URL 编码，实际项目也可在应用中由用户名、密码等独立变量组装。

### 4.1 首次启动

```bash
cd ~/agent/infra
docker compose -f compose.yml up -d
docker compose -f compose.yml ps

cd ~/agent/app
docker compose -f compose.yml pull
docker compose -f compose.yml up -d
docker compose -f compose.yml ps
docker compose -f compose.yml logs --tail=100 api web
```

### 4.2 发布新版本

在 Windows 构建并推送新版本后，SSH 登录 Linux VM，更新 `app/.env` 里的 `API_VERSION` 和/或 `WEB_VERSION`，再执行：

```bash
cd ~/agent/app
docker compose -f compose.yml pull api web
docker compose -f compose.yml up -d api web
docker compose -f compose.yml ps
docker compose -f compose.yml logs --tail=100 api web
```

这里替换的是应用容器。`infra` 项目不会被这组命令操作，数据库/Redis 数据卷也不会因为更新应用而删除。Compose 的 `up -d` 会按配置创建或重建目标服务；它不等于严格零停机，单实例应用重建时可能有短暂中断。真正无中断通常需要多实例、负载均衡和健康检查，初学/单机阶段先接受短暂切换并安排低流量时段。数据库结构变更要先做备份并采用兼容迁移，不能假设新旧代码都能直接使用新表结构。

回滚时把版本号改回上一个镜像标签，再执行相同的 `pull`、`up -d`。数据库迁移若不可逆，应用回滚不一定能单独恢复服务，所以发布前要备份数据库。

## 5. 最容易踩的三个坑

1. **把不同网络里的地址混为一谈。** Mac 开发后端连数据库用 `VM_IP:5432`；部署后的容器连数据库用 `db:5432`。容器内的 `localhost` 指容器自身，不指 Mac 或 Linux 主机。先确认开发机、VM、Docker 网络各自的地址边界。
2. **误删数据卷或没有备份。** `docker compose down -v` 会删除该项目声明的卷，可能清空数据库。日常停服务用 `docker compose down`（不带 `-v`）；备份并验证恢复流程。镜像可重建，数据库数据不能靠镜像恢复。
3. **把密钥放进代码、镜像或错误地暴露服务。** `.env` 加入 `.gitignore`，镜像构建时用 `.dockerignore` 排除它；服务器密钥限制文件权限。生产 DB/Redis 不发布公网端口，应用只在必要端口对外提供服务，开发端口也限制在可信网络。

## 6. 建议的学习与搭建顺序

1. 在 Linux VM 用 Docker Compose 启动 PostgreSQL 和 Redis，确认数据卷存在并学会查看日志。
2. 在 Mac 写最小 FastAPI：健康检查、数据库连接、一个增删查接口；通过 VM 地址连接数据库。
3. 在 Windows 写最小 Next.js 页面，通过 `/api` rewrites 调用 Mac 的 FastAPI。
4. 把 API 和 Web 各自做成镜像，推送带版本号的标签。
5. 在 VM 用独立的 `infra`、`app` Compose 项目部署；验证只更新 `app` 不会删除 DB 数据。
6. 以上跑通后，再逐项学习 Agent：模型 API、工具调用、对话历史、任务状态、权限和用量控制。每次只引入一个新组件。

**先记住一条原则：** 开发阶段机器之间通过可达的主机 IP 和发布端口通信；部署阶段容器优先通过 Docker 网络中的服务名通信；有状态数据单独持久化并备份。
