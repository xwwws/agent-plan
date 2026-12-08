# 03 JWT 登录认证

## 做什么

用临时演示账号实现登录签发 JWT，并保护 `/users/me`。本阶段只学令牌；真实注册用户写数据库在第 04 阶段完成。

## 技术

PyJWT、Argon2 密码哈希、OAuth2 Bearer、环境变量。

## 邮件验证码说明

当前计划不发送真实邮件验证码：投递到真实邮箱需要 SMTP 服务器/邮件服务商，自建也要维护独立邮件服务器与 DNS。按“不外接邮件服务”的要求，先实现 JWT 登录，不加邮件发送依赖。可在本地用 Mailpit 捕获测试邮件学习流程，但它不负责把邮件送到真实邮箱，也不能用于生产。

## 命令

```bash
source .venv/bin/activate
pip install pyjwt 'pwdlib[argon2]' pydantic-settings
pip freeze > requirements.txt
openssl rand -hex 32
```

生成密钥放入本地 `.env` 的 `JWT_SECRET_KEY`，不要提交。实现后在 `/docs` 登录并用 Authorize 测试；再用无 Token 请求验证 401。参考路线 `03_JWT登录认证.md`。
