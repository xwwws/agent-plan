# 03 JWT 登录认证

## 本阶段结果

登录接口验证凭证并返回 JWT；受保护接口从 `Authorization: Bearer <token>` 读取 Token，验证后返回当前用户。下一阶段再将测试账号替换成 PostgreSQL 用户。

## JWT 是什么

JWT 是带签名的声明载体。签名可验证内容未被篡改，但 JWT **默认不是加密的**，不要把密码、密钥或敏感信息放进 Payload。设置合理过期时间；密钥来自环境变量，不写进代码或 Git。

## 安装依赖

```bash
source .venv/bin/activate
pip install pyjwt pwdlib[argon2] pydantic-settings
pip freeze > requirements.txt
```

## 接口约定

```text
POST /api/v1/auth/login
请求：{"username":"demo","password":"..."}
响应：{"access_token":"...","token_type":"bearer"}

GET /api/v1/users/me
请求头：Authorization: Bearer <access_token>
响应：{"username":"demo"}
```

Swagger `/docs` 可通过 Authorize 按钮填入 Token 测试。

## 实现步骤

1. 用 Pydantic 定义登录输入与 Token 输出 Schema。
2. 创建配置模块读取 `JWT_SECRET_KEY`、算法和过期分钟数。
3. 用 Argon2 对演示密码哈希并验证；不能明文存密码。
4. 登录通过后签发 JWT，至少包含 `sub`（用户标识）和 `exp`（过期时间）。
5. 写 FastAPI 认证依赖，从 Bearer Header 取 Token，验证签名和过期时间。
6. 写 `GET /users/me`，只有 Token 有效才返回用户信息。
7. 验证缺少 Token、伪造 Token、过期 Token 都返回 401。

`.env` 示例（仅本地，不提交）：

```env
JWT_SECRET_KEY=填入随机生成的长密钥
JWT_EXPIRE_MINUTES=30
```

生成密钥：`openssl rand -hex 32`。提交 `.env.example` 时只写变量名和假值。

## 重要边界

这是为了先学会 JWT 流程的临时演示登录。测试账号可放在本地配置或代码常量中，但只能用于本地练习。第 4 阶段要将用户表、注册、密码哈希校验和 JWT 的 `sub` 绑定到数据库用户 ID。若浏览器用 Cookie 保存 JWT，还需额外考虑 CSRF、Cookie 属性和登出策略；本阶段先用 Bearer 便于理解。

## 登录邮件验证码的取舍

本路线**暂不实现真实邮件验证码**，因为把验证码投递到外部邮箱需要 SMTP 邮件服务器或邮件服务商；FastAPI 里写生成验证码的代码并不能自行把邮件送到互联网邮箱。自建邮件服务器也需要独立服务器、域名 DNS、反垃圾/投递配置和运维，不是“只加几段应用代码”。

先完成 JWT 登录。将来如果你接受邮件服务依赖，可接 SMTP；若只是想本地练验证码流程，可以在开发环境用 Mailpit 这类本地邮件捕获服务，邮件只进入本机测试收件箱，不会发到真实邮箱。开发验证码不能用于生产。

## 完成标准

- 正确凭证可获得 JWT。
- 有效 Token 能访问受保护接口。
- 缺失/篡改/过期 Token 不能访问。
- JWT Secret 不在代码、仓库或镜像中。

参考：[FastAPI OAuth2 与 JWT 官方教程](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/)
