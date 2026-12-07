# Linux VM 服务器安装与部署教程

本教程从一台刚安装好的 Linux VM 开始，按 [02_AI_Agent项目_双机开发与手动部署指南.md](02_AI_Agent项目_双机开发与手动部署指南.md) 的结构安装 Docker、Docker Compose、PostgreSQL、Redis 和 Nginx，并为后续部署 FastAPI 与 Next.js 做准备。

> **系统前提**：下面命令按 Ubuntu Server 24.04 LTS 编写，也适用于多数较新的 Ubuntu 版本。开始前先确认系统发行版；如果是 Debian、Rocky Linux、AlmaLinux、CentOS Stream 或其他系统，不要照抄 Ubuntu 的 Docker 软件源命令。服务角色采用：PostgreSQL/Redis 运行在 Docker 中，Nginx 安装在 Linux 主机上，后续 API/Web 在 Docker 中。

## 1. 最终会搭成什么样

```text
浏览器
  │ HTTP 80 / HTTPS 443
  ▼
Linux VM：Nginx（宿主机服务）
  │ 转发到 Web 容器端口
  ▼
Docker 网络 agent-net
  ├── web：Next.js（仅 Nginx 可访问）
  ├── api：FastAPI（仅 Docker 内部访问）
  ├── db：PostgreSQL（持久化 Docker volume）
  └── redis：Redis（持久化 Docker volume）
```

外部只开放 SSH（22）和网站端口（80/443）。生产环境不把 5432、6379、8000、3000 暴露到外部网络。容器间使用服务名通信，例如 `db:5432`、`redis:6379`、`web:3000`。

## 2. 登录并检查系统

从 Mac 或 Windows 通过 SSH 登录 VM（将用户名和地址替换为自己的）：

```bash
ssh 用户名@VM_IP
```

查看发行版、CPU 架构、磁盘空间和 IP：

```bash
cat /etc/os-release
uname -m
df -h
ip -br addr
```

确认 `/etc/os-release` 中是 Ubuntu，再继续。常见 CPU 架构为 `x86_64`（也显示为 `amd64`）或 `aarch64`（也显示为 `arm64`）；之后拉取的应用镜像必须支持 VM 的架构。

## 3. 更新系统并准备基础工具

先更新软件包。系统若提示重启，完成重启后重新 SSH 登录：

```bash
sudo apt update
sudo apt upgrade -y
sudo apt install -y ca-certificates curl gnupg openssl ufw
```

### 3.1 设置时区和主机名（可选）

```bash
sudo timedatectl set-timezone Asia/Shanghai
sudo hostnamectl set-hostname agent-vm
```

## 4. 配置防火墙

先允许 SSH，再启用防火墙，避免把自己锁在 VM 外面。若 SSH 不是 22 端口，先放行实际端口：

```bash
sudo ufw allow OpenSSH
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status verbose
```

还要检查虚拟化软件或云平台的网络规则。NAT 模式下需配置宿主机到 VM 的 SSH/HTTP/HTTPS 端口转发；桥接模式下确认宿主机和开发机能访问 VM 的局域网 IP。不要添加对公网开放 5432、6379 的规则。

## 5. 安装 Docker Engine 和 Compose 插件

以下使用 Docker 官方 Ubuntu 软件源。Docker Compose v2 作为 Docker CLI 插件安装，命令形式是 `docker compose`（中间有空格），不需要安装旧版 Python `docker-compose`。

```bash
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
```

```bash
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo \"${UBUNTU_CODENAME:-$VERSION_CODENAME}\") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
```

```bash
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo systemctl enable --now docker
```

验证版本和服务状态：

```bash
sudo docker version
sudo docker compose version
sudo systemctl status docker --no-pager
```

### 5.1 是否将当前用户加入 docker 组

`sudo docker ...` 是默认安全做法。若为了少输入 sudo 而执行 `sudo usermod -aG docker "$USER"`，需退出 SSH 并重新登录才生效；`docker` 组成员实际拥有接近 root 的主机控制权，只给可信管理员使用。初学部署可始终使用 `sudo docker`，后文命令也统一写 `sudo`。

## 6. 创建服务目录和 Docker 内部网络

用当前登录用户维护 Compose 文件，密钥文件只允许用户读取：

```bash
mkdir -p ~/agent/infra ~/agent/app ~/agent/nginx
chmod 700 ~/agent
sudo docker network create agent-net
sudo docker network ls
```

如果提示网络已存在，说明已创建过，可继续。后续 Compose 文件使用外部网络 `agent-net`，因此两个项目可以互相访问。

## 7. 安装并启动 PostgreSQL 与 Redis

本教程用 Docker 容器运行数据库和缓存，便于与 02 指南中的应用容器网络保持一致。它们会自动随 VM 开机启动，数据放在 Docker 命名卷中。**不要同时安装宿主机 PostgreSQL/Redis，以免端口和数据位置混乱。**

### 7.1 生成数据库密码

生成一段强随机密码并妥善保管。复制时不要把密码发到聊天、代码仓库或截图中：

```bash
openssl rand -hex 24
```

### 7.2 写入 infra 环境变量

在 `~/agent/infra/.env` 中设置数据库参数。下面用 `nano` 编辑器，保存是 `Ctrl+O`、回车，退出是 `Ctrl+X`：

```bash
nano ~/agent/infra/.env
```

文件内容示例，替换密码：

```env
POSTGRES_DB=agent
POSTGRES_USER=agent
POSTGRES_PASSWORD=替换成刚生成的随机密码
```

收紧权限：

```bash
chmod 600 ~/agent/infra/.env
```

### 7.3 编写 infra Compose 文件

```bash
nano ~/agent/infra/compose.yml
```

填入：

```yaml
services:
  db:
    image: postgres:16
    container_name: agent-db
    restart: unless-stopped
    env_file: .env
    volumes:
      - postgres_data:/var/lib/postgresql/data
    networks:
      - agent-net
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U $$POSTGRES_USER -d $$POSTGRES_DB"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    container_name: agent-redis
    restart: unless-stopped
    command: ["redis-server", "--appendonly", "yes"]
    volumes:
      - redis_data:/data
    networks:
      - agent-net
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 5

volumes:
  postgres_data:
  redis_data:

networks:
  agent-net:
    external: true
```

这里故意没有 `ports` 配置，意味着数据库和 Redis 只在 Docker 网络内部可访问。启动：

```bash
cd ~/agent/infra
sudo docker compose -f compose.yml config
sudo docker compose -f compose.yml pull
sudo docker compose -f compose.yml up -d
sudo docker compose -f compose.yml ps
sudo docker compose -f compose.yml logs --tail=80 db redis
```

`config` 用来检查 YAML 和变量；`ps` 应显示两个服务为运行/健康状态。手动检查数据库：

```bash
sudo docker exec -it agent-db sh -c 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
sudo docker exec -it agent-redis redis-cli ping
```

预期分别看到 `accepting connections` 和 `PONG`。PostgreSQL 初始化后，修改 `.env` 里的 `POSTGRES_PASSWORD` 不会自动修改数据库内现存用户密码；需要通过 SQL 修改，不能只改环境变量。

## 8. 安装 Nginx

Nginx 安装在 Linux VM 主机上，之后接收浏览器的 80/443 请求，再代理到 Next.js 容器。它不负责连接数据库。

```bash
sudo apt install -y nginx
sudo systemctl enable --now nginx
sudo systemctl status nginx --no-pager
```

在能访问 VM 的浏览器打开 `http://VM_IP`，应能看到 Nginx 默认欢迎页。若打不开，检查 UFW、虚拟机 NAT/桥接端口规则以及云平台安全组（若适用）。

### 8.1 先准备反向代理配置

应用容器还没有启动，所以先备好配置文件，稍后启动 Web 后再启用。将 `server_name` 换成自己的域名；尚无域名时可暂用 VM IP，或写 `_` 作为默认站点：

```bash
sudo nano /etc/nginx/sites-available/agent
```

示例配置：

```nginx
server {
    listen 80;
    listen [::]:80;
    server_name example.com;

    location / {
        proxy_pass http://127.0.0.1:3000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

此时先不启用，等第 10 节发布 Web 容器后再执行启用命令。生产环境建议使用域名并配置 HTTPS；如果只有内网学习环境，可先在内网用 HTTP 验证。

## 9. 备份基础数据

Docker volume 能让数据在容器重建后保留，但它不是备份。至少先了解 PostgreSQL 导出命令：

```bash
sudo docker exec agent-db sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' > ~/agent/postgres-$(date +%F).sql
```

查看备份文件是否生成且非空：

```bash
ls -lh ~/agent/*.sql
```

备份文件还应复制到 VM 以外的安全位置。恢复操作会覆盖或导入数据，首次恢复前先在测试环境练习。Redis 是否需要备份取决于里面存放的数据；可重建缓存通常不需要，但持久任务状态需要单独设计备份策略。

## 10. 为后续应用部署做好准备

后续 Windows 构建并推送 API/Web 镜像，VM 通过 `~/agent/app/compose.yml` 启动它们。应用 Compose 中 Web 发布端口应绑定到回环地址，让只有本机 Nginx 能访问：

```yaml
ports:
  - "127.0.0.1:3000:3000"
```

API 不配置 `ports`，仅加入 `agent-net`。数据库连接地址使用 `db:5432`，Redis 地址使用 `redis:6379`，Next.js 服务端代理目标使用 `http://api:8000`。这些是容器网络服务名，不要写 VM 的公网 IP 或 `localhost`。

等 Web 容器成功启动后，启用 Nginx 站点：

```bash
sudo ln -s /etc/nginx/sites-available/agent /etc/nginx/sites-enabled/agent
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl reload nginx
```

若尚未配置域名，把配置里的 `server_name example.com;` 改成 VM IP 或 `server_name _;`。`nginx -t` 必须先显示配置测试成功再 reload。若 Web 未启动，Nginx 会返回 502，这是上游服务未就绪的表现。

### 10.1 配置 HTTPS（有域名时）

先确保域名 A/AAAA 记录指向 VM，并且 80/443 已从客户端网络放通。再安装 Certbot：

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d example.com
```

按提示提供可用邮箱并选择 HTTP 到 HTTPS 跳转。用真实域名替换 `example.com`；没有域名时不能按此方式签发公网可信证书。证书到期续期由系统定时任务处理，可用 `sudo certbot renew --dry-run` 做续期演练。

## 11. 日常维护命令

```bash
# 查看容器
sudo docker ps -a

# 查看基础服务状态与日志
cd ~/agent/infra
sudo docker compose -f compose.yml ps
sudo docker compose -f compose.yml logs -f db redis

# 查看 Nginx 状态和日志
sudo systemctl status nginx --no-pager
sudo journalctl -u nginx --since today --no-pager

# 检查 Docker 磁盘占用
sudo docker system df
df -h
```

不要为了“清理空间”随手运行 `docker system prune --volumes` 或 `docker compose down -v`：它们可能删除数据库卷。更新应用只在 `~/agent/app` 执行 pull/up，不要动 `infra` 项目。

## 12. 常见故障排查

| 现象 | 先检查 |
|---|---|
| SSH 无法连接 | VM IP、SSH 服务/端口、NAT 转发、宿主机网络和防火墙规则 |
| 浏览器打不开 VM | Nginx 是否运行、UFW 80/443、虚拟机端口转发、域名解析 |
| Docker 命令报权限错误 | 使用 `sudo docker`；若加入 docker 组，退出 SSH 后重新登录 |
| Compose 找不到 | 使用 Docker Compose v2：`sudo docker compose version`，不是连字符的 `docker-compose` |
| 容器拉取失败 | VM 是否能出网、Docker Hub 登录/限流、镜像名/标签、CPU 架构是否匹配 |
| 数据库连接被拒绝 | API 与 DB 是否在同一 `agent-net`、服务名是否为 `db`、健康状态和密码配置 |
| Nginx 返回 502 | Web 容器是否运行、是否发布 `127.0.0.1:3000`、宿主机 `curl http://127.0.0.1:3000` 是否成功 |
| 重启后服务没起来 | `restart: unless-stopped`、Docker 是否启用开机启动、Compose 日志和系统磁盘空间 |

## 13. 完成检查清单

- [ ] 已确认 VM 是 Ubuntu，或已改用对应发行版的安装步骤。
- [ ] SSH 可用，UFW 放行 SSH、80、443；未开放 PostgreSQL/Redis 公网端口。
- [ ] `sudo docker version` 和 `sudo docker compose version` 正常。
- [ ] `agent-net` 网络已创建。
- [ ] `agent-db`、`agent-redis` 正常运行并通过健康检查。
- [ ] PostgreSQL 与 Redis 使用 Docker 卷，没有映射到公网端口。
- [ ] Nginx 正常运行，配置只在 Web 容器启动后启用。
- [ ] 数据库密码未提交到代码；`.env` 权限为 600。
- [ ] 已生成数据库备份，并知道备份文件还需复制到 VM 外。

完成以上步骤后，服务器底座就准备好了。下一步按 02 指南在 Windows 构建并推送镜像，再在 Linux VM 创建 `app/compose.yml` 和应用 `.env`，启动 FastAPI、Next.js，最后让 Nginx 代理到 Web 服务。
