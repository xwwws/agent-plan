# M4 接入模型 API

> 状态见 [00_学习计划总览](./00_学习计划总览.md) 进度看板。

## 一句话目标

问一句话，回答是**一个个字冒出来**的，不是等十几秒突然全出现。

---

## 为什么流式是这一关的核心

非流式调用三行代码就能跑通，学不到东西。真正要学的是：**一次请求的生命周期被拉长到几十秒时，中间会出什么事**——代理缓冲、连接超时、用户中途关页面、token 用超了。

这些坑在 M3 的「请求-响应」模型里根本不存在。而这套流式管道，M5 的工具调用、M6 的上下文压缩都要复用。所以这一关值得慢一点。

---

## 验收标准

1. 发一句话，回答是逐段出现的（不是一次性出现）
2. 后端日志能看到本次调用的 `prompt_tokens` / `completion_tokens`
3. 换模型（比如从 A 换到 B）**只改环境变量**，不改代码
4. 在浏览器 DevTools 里，**看不到 API Key**（只在服务端）
5. 用户中途关掉页面，后端不会挂、不会泄漏连接
6. 走 nginx 也一样流式（`/api/agent` 前缀下）

第 6 条你已经踩过一半了——`04_Docker与部署.md` 里 `proxy_buffering off` 和 `proxy_read_timeout 300s` 就是为这个准备的，这次来验证它到底管不管用。

---

## 要学的知识点

### 必须搞懂

| 知识点 | 到什么程度 |
| --- | --- |
| **OpenAI 兼容协议** | `POST /v1/chat/completions` 的请求体结构；`messages` 数组就是 M3 那张表的内容 |
| **流式的数据格式** | SSE：`data: {...}\n\n`，每块 delta 含 `choices[0].delta.content`，结束是 `data: [DONE]` |
| **FastAPI 侧** | `StreamingResponse` + 生成器；为什么不能用普通 `return` |
| **前端侧** | `fetch` + `response.body.getReader()` + `TextDecoder`；`EventSource` 为什么用不了（不能 POST） |
| **`base_url` 差异** | DeepSeek / 通义 / OpenAI 都兼容这套协议，改 `base_url` + `model` 即可 |
| **密钥管理** | Key 只进后端 `.env`；`.env` 在 `.gitignore` 和 `.dockerignore` 里都有（已有） |

### 加分

- `stream_options: {"include_usage": true}` 让流式响应也带上 usage
- 心跳注释 `: ping\n\n` 防止中间层断开空闲连接
- 客户端断开的检测：`Request.is_disconnected()`，及时中止上游请求省钱
- 首 token 延迟（TTFT）vs 总耗时的区分，这才是流式体验的真实指标

---

## 开工清单

### 1. 抽象一层，别直接调 SDK

```
app/services/llm.py
    ├── 读配置（base_url / api_key / model 从 .env）
    ├── stream_chat(messages) -> AsyncIterator[str]
    └── 记录 usage 到消息的 metadata
```

理由：M5 要加 `tools` 参数、M6 要加摘要调用，都得走这层。现在不抽，后面三处重复。

### 2. 配置

```ini
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_API_KEY=sk-xxxx
LLM_MODEL=deepseek-chat
```

> 前缀统一用 `LLM_` 而不是 `OPENAI_`，换供应商时不用改代码里的变量名。

### 3. 后端

```python
@router.post("/conversations/{cid}/messages")
async def send_message(cid: str, body: SendIn, db: Session = Depends(get_db)):
    # 1. 存用户消息
    # 2. 取历史（M3 的接口，limit 控制）
    # 3. 返回 StreamingResponse(gen(), media_type="text/event-stream")
    # 4. gen() 里逐块 yield，结束时把完整回答存库 + 写 usage
```

关键顺序：**先返回流，再在流结束时入库**。不要等全部生成完才返回——那就退化成非流式了。

### 4. 前端

```tsx
const res = await fetch(`/api/agent/conversations/${cid}/messages`, {
  method: 'POST',
  body: JSON.stringify({ content }),
})
const reader = res.body!.getReader()
const decoder = new TextDecoder()
// 循环 read() → decode → 按 \n\n 切 SSE 帧 → 取 delta → setState 追加
```

要处理的边界：
- 帧可能被 TCP 切开（一个 `read()` 拿到半帧），必须缓冲拼接
- `[DONE]` 要识别并停止
- 错误帧（`data: {"error": ...}`）要展示给用户，不是静默吞掉

### 5. Nginx 验证

已有配置里确认这两行在：

```nginx
proxy_buffering off;
proxy_read_timeout 300s;
```

关掉浏览器标签页，观察 `docker compose logs -f nginx` 有没有 `upstream prematurely closed connection`——这个报错不致命，但说明你在中断处理上还没做干净。

---

## 常见坑

| 坑 | 表现 | 解法 |
| --- | --- | --- |
| 前端一次性收到全部内容 | 流式失效 | 排查顺序：后端是不是真流 → nginx 有没有 `proxy_buffering off` → 前端有没有 `await res.json()`（这个大错特错） |
| SSE 帧被切断 | 前端 JSON.parse 报错 | 用缓冲区累积，按 `\n\n` 完整切开再解析 |
| 中文乱码 | 出现 � | `TextDecoder` 默认 UTF-8 没问题，但要在**完整帧**上 decode，不要在半个多字节字符处切 |
| Key 泄露到前端 | DevTools 能看到 | Key 只在后端环境变量，前端永远只请求自己的 `/api` |
| 容器里读不到 `.env` | `LLM_API_KEY is None` | compose 里 `env_file` 要加上；或者把变量显式写进 `environment` |
| 长回答超时 | 60 秒后断开 | 提升 `proxy_read_timeout`、SDK 层设 `timeout`、考虑分段 |
| 存库时机错 | 刷新后最后一条丢了 | 在生成器 `finally` 里入库，异常也要存（半截回答也有价值） |

---

## 一条判断标准

如果拿不准自己是不是真做成了流式，用这个方法验证：

```bash
curl -N -X POST http://localhost:8000/conversations/<id>/messages \
  -H 'Content-Type: application/json' \
  -d '{"content":"用三句话解释什么是向量数据库"}'
```

`-N` 关掉 curl 自己的缓冲，**如果输出是一段段出现的，就是真流式**；如果卡几秒然后刷出全部，就是假流式，回去查。

---

## 产出

- 代码：`app/services/llm.py`、改造后的发消息接口、前端流式渲染
- 笔记：`agent-note/05_Agent核心.md` 的「模型 API 调用」待办划掉，补一节「SSE 从后端到前端的完整链路」
- 一条排障路径记录：假流式的三层排查法（后端 / 代理 / 前端）

---

## 收尾自检

1. 一次对话花了多少钱？我在哪能看到？
2. 用户连续发两条消息，第二次请求里带了几条历史？会不会超上下文？
3. 如果模型 API 挂了，用户看到什么？我有没有兜底文案？
4. 我的 `messages` 数组里，`role` 的顺序符合模型要求吗？（`system` 在最前，`tool` 必须在对应 `assistant` 之后）
