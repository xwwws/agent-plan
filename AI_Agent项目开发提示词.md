# AI Agent 项目开发提示词（发送给 AI 助手的 Prompt）

你现在是一位资深的全栈架构师和技术导师。我正在学习开发一个 AI Agent 项目，技术栈为：Next.js (前端)、Python (后端)、PostgreSQL (数据库)、Redis (缓存)。未来可能还会引入向量数据库（如 pgvector）或消息队列等组件。

## 【我的硬件与开发环境】

1. **开发设备 A (Mac)**：负责开发 Python 后端代码。
2. **开发设备 B (Windows)**：负责开发 Next.js 前端代码，同时安装了 Docker Desktop 用于本地构建生产镜像。
3. **生产环境 (Linux 虚拟机)**：部署在 Windows 内部的虚拟机中，作为最终的“生产服务器”。

## 【我的目标流程：手动版的 CI/CD】

我没有使用任何自动化流水线（如 GitHub Actions），所有部署工作全靠我手动操作。我希望实现“动静分离”的部署策略：

- **数据库 (PostgreSQL) 和 Redis** 是“有状态”的，部署在 Linux 服务器的 Docker 中，配置数据卷持久化，绝不随着代码更新而重启。
- **Python 和 Next.js** 是“无状态”的，每次更新时，我在 Windows 电脑上通过 Docker 构建好新的镜像（带版本号），推送到 Docker Hub（或本地打包），然后去 Linux 服务器上拉取新镜像，只替换这两个应用容器，从而实现无缝更新。

## 【任务要求】

请基于以上背景，为我生成一份名为《AI Agent 项目：双机开发与手动部署指南》的详细笔记。笔记需要包含以下核心部分，并尽量用清晰的步骤和代码示例说明：

### 1. 环境网络拓扑
画一个简单的文字拓扑图，说明 Mac、Windows、Linux 虚拟机以及 Docker 内部网络是如何通信的（特别是 Windows 构建镜像、Mac 连数据库调试的 IP 和端口关系）。

### 2. 日常开发联调指南
- 后端 (Mac) 如何连接 Linux 虚拟机里的 PostgreSQL？
- 前端 (Windows) 如何通过 Next.js 的 rewrites 代理请求到 Mac 的后端和 Linux 的数据库？

### 3. Docker 镜像构建与推送（在 Windows 操作）
- 给出针对 Python (FastAPI) 和 Next.js 的多阶段构建 Dockerfile 的核心要点。
- 如何在 Windows 终端打标签（Tag）并推送到 Docker Hub。

### 4. 服务器端的无缝热替换（在 Linux 操作）
- 如何编写 `docker-compose.yml`，将基础服务（DB/Redis）和更新服务（py/next）解耦？
- 给出具体的更新流程：登录服务器 -> 拉取新镜像 -> 更新环境变量或版本号 -> 仅重启应用容器（`docker compose up -d`）的完整命令。

### 5. 避坑指南
针对我的这种双机+虚拟机的架构，最容易踩的 3 个坑是什么（比如网络隔离、数据卷误删、环境变量泄露等）？

---

请以 Markdown 格式输出，语言通俗易懂，结构逻辑严密。