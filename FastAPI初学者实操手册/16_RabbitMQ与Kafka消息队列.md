# 16 RabbitMQ 与 Kafka 消息队列

## 做什么

将耗时 Agent 任务放到后台 Worker：FastAPI 创建任务，RabbitMQ 传递任务 ID，Worker 执行并把状态写 PostgreSQL。Kafka 作为对比学习，不部署进当前项目。

## 技术

RabbitMQ、Pika Python 客户端、Docker Compose、durable queue、persistent message、ack/retry/dead-letter、任务幂等。Kafka 了解 topic/partition/offset/consumer group 即可。

## 开发环境命令

在项目的 Compose 文件加入 RabbitMQ 开发服务后：

```bash
docker compose up -d rabbitmq
docker compose ps
docker compose logs --tail=80 rabbitmq
source .venv/bin/activate
pip install pika
pip freeze > requirements.txt
```

管理界面如在开发机临时映射，可访问 `http://localhost:15672`；不要将管理端口暴露到公网。应用容器通过 Compose 服务名 `rabbitmq:5672` 连接。

## 编码步骤

1. 建 `tasks` 表和 `POST /api/v1/agent/tasks`，先插入 `pending` 任务记录。
2. 发布消息 `{task_id: ...}`，启用 publisher confirm。
3. 单独运行 `python -m app.worker` 消费队列；先完成一个 sleep/模拟任务，再接 Agent 执行。
4. 成功后更新 PostgreSQL 为 `done` 并 ack；可重试异常延迟/有限次重试，最终失败进 dead-letter queue。
5. 增加 `GET /api/v1/agent/tasks/{id}`，只能让任务所属用户读取状态。
6. 重复发送同一 task_id，确认不会重复写结果。

RabbitMQ 先在开发 Compose 里运行并持久化卷。Kafka 本阶段只做架构概念笔记；真有事件回放/多消费者需求后再开新实验。
