# 16 RabbitMQ 与 Kafka 消息队列

## 本阶段结果

把耗时的 Agent 多步任务从 HTTP 请求中拆出来：API 创建任务并投递消息，后台 Worker 消费任务、更新 PostgreSQL 状态，前端查询任务进度。

## 先做 RabbitMQ，Kafka 先学习概念

- **RabbitMQ**：面向任务队列/工作分发，适合“有一个任务要处理，处理完确认”的后台任务。这个 Agent 项目先用它跑通一个任务。
- **Kafka**：面向持久事件流和多个消费者订阅/回放，适合大量事件、事件日志和流式数据平台；本项目单机阶段不需要部署 Kafka。
- 两者不是必须二选一的“Agent 功能组件”；若没有后台耗时任务，先不要加消息队列。

## RabbitMQ 任务闭环

```text
POST /agent/tasks
   → PostgreSQL 写 task(status=pending)
   → RabbitMQ 发布 task_id
   → Worker 消费并执行 Agent
   → PostgreSQL 更新 running/done/failed 与结果
   → 前端轮询 GET /agent/tasks/{id}
```

消息里尽量只放 `task_id` 和必要的版本信息，不重复塞整段对话/敏感内容。数据库保存权威任务状态，RabbitMQ 负责可靠地传递“去处理这个任务”的消息。

## 实施步骤

1. 在 Docker Compose 加 RabbitMQ（管理界面仅开发环境开放），设置账号密码和持久化卷。
2. 安装 Python 客户端 `pika`，FastAPI 启动时连接 Broker。
3. 创建 durable queue，发布 persistent message；生产者确认消息被 Broker 接收。
4. API 先在 PostgreSQL 建任务记录，再发布 `task_id`。
5. 单独启动 Worker 进程消费任务；完成后 ack，失败按策略重试，最终失败进入 dead-letter queue。
6. 消费逻辑做到幂等：同一个 task_id 重复投递不能重复产生副作用。
7. 前端通过任务状态 API 轮询；之后需要实时状态再做 SSE/WebSocket。
8. 模拟 Worker 在处理过程中崩溃，确认未 ack 消息会重新投递，任务状态最终一致。

注意“写数据库”和“发消息”之间存在双写故障窗口。初学版可先实现并记录边界；若必须保证绝不丢任务，后续学习 Transactional Outbox（事务 Outbox）模式。

## Kafka 何时再学

只有当系统要把同一批事件交给多个消费者、需要长时间保留并回放事件、吞吐量/事件流处理成为真实需求时，再另做 Kafka 原型。学习 Kafka 需要理解 topic/partition/offset/consumer group、顺序、重复消费和保留策略。不要为了“学 Agent”在单机项目里同时运行 RabbitMQ 与 Kafka。

## 完成标准

- HTTP 请求能快速返回 task_id，Worker 在后台执行。
- PostgreSQL 状态可在重启后恢复；RabbitMQ 负责分发，不是唯一结果存储。
- Worker 崩溃可重投；重复消息安全；失败有重试与死信处理。
- 能说清本项目为何选 RabbitMQ，什么规模/需求下才评估 Kafka。

参考：[RabbitMQ 官方教程](https://www.rabbitmq.com/tutorials)；[Apache Kafka 官方介绍](https://kafka.apache.org/documentation.html)。
