# 11 MCP 与工具接入

## 本阶段结果

理解 MCP（Model Context Protocol）如何用标准协议连接 AI 应用与外部工具/数据；自己写一个 MCP Server，再让 Agent 后端作为 MCP Client 发现并调用工具。

## 先区分普通工具与 MCP

- 普通工具：同一应用里的 Python 函数，最适合先完成 Agent 工具循环。
- MCP：客户端与服务器之间约定的一套协议，让工具/资源/提示可被不同支持 MCP 的 Host 以统一方式发现和调用。
- MCP 不等于 Agent，不负责替你决定何时调用，也不自动解决授权、安全和业务逻辑。

MCP 常见能力包括：**Tools**（执行动作）、**Resources**（提供上下文数据）、**Prompts**（可复用提示模板）。模型调用工具的决策仍由 Agent Host/应用流程负责。

## 学习步骤

1. 先完成阶段 07 的循环和阶段 08 的普通工具，理解调用机制。
2. 用 Python MCP SDK 创建一个小 MCP Server，只暴露 `get_time` 或只读统计工具。
3. 使用 MCP Inspector 或 SDK Client 连接服务，列出工具并调用。
4. 在 FastAPI Agent 中添加 MCP Client：发现工具描述、参数 Schema，并映射为模型支持的工具格式。
5. 模型决定调用后，由 Agent 将请求交给 MCP Client，再把结果反馈给模型。
6. 设置允许连接的服务器清单、超时、权限、审计和结果大小限制。
7. 对涉及写操作的工具加入用户确认与幂等保护。

## 什么时候需要 MCP，什么时候普通函数就够

| 情况 | 选择 |
|---|---|
| 工具只在当前 FastAPI 项目内部使用，工具数量少 | 普通 Python 函数/注册表，先不引 MCP |
| 同一工具要被多个 AI Host/客户端复用 | 评估 MCP Server |
| 工具由另一个团队维护，需要独立部署和版本边界 | MCP 可作为标准接口候选，同时设计鉴权和运维 |
| 只是想让模型多调用一个本地函数 | MCP 通常增加协议和连接复杂度，先用普通工具 |
| 工具涉及写入、金钱、账户或敏感数据 | 是否用 MCP 都必须做权限、确认、审计；协议本身不会替你授权 |

本项目先以普通工具完成核心 Agent，再实现一个小 MCP Server 做学习与互操作验证。只有存在跨应用复用需求时，才把业务工具迁移为正式 MCP 服务。

## 架构图

```text
用户 → FastAPI Agent Host → 模型
              │ 模型选择工具
              ▼
         MCP Client ──协议请求──> MCP Server ──> 有权限的业务能力
              ▲                    │
              └──── 工具结果 ──────┘
```

MCP Server 可以本地运行，也可以远程部署。不同传输方式的会话和认证要求不同；先用官方 SDK 与本地/开发环境完成闭环，再部署远程服务。

## 完成标准

- 能说清 Client、Server、Host 的角色。
- 能发现 Tools/Resources/Prompts，并调用一个 Tool。
- MCP 返回的工具结果能进入 Agent 后续模型上下文。
- 不因接入 MCP 而绕过现有用户授权和工具安全检查。

参考：[MCP Python SDK 官方文档](https://py.sdk.modelcontextprotocol.io/)、[Python SDK First Steps](https://py.sdk.modelcontextprotocol.io/get-started/first-steps/)。安装时确认 SDK 主版本与所读文档一致。
