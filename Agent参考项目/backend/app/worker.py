import json
import logging
import pika
from sqlalchemy import select
from app.core.config import settings
from app.db.session import SessionLocal
from app.models import AgentTask
from app.services.llm import get_client

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("agent-worker")
QUEUE = "agent.tasks"

def process(task_id: str):
    db = SessionLocal()
    try:
        task = db.scalar(select(AgentTask).where(AgentTask.id == task_id).with_for_update())
        if not task or task.status == "done":
            return
        task.status = "running"; db.commit()
        # A real task runner should persist step-level state and use idempotency keys.
        prompt = task.payload["prompt"]
        response = get_client().chat.completions.create(
            model=settings.llm_model,
            messages=[{"role": "system", "content": "你是中文 Agent 助手。"}, {"role": "user", "content": prompt}],
        )
        task = db.get(AgentTask, task_id)
        task.status = "done"
        task.result = {"answer": response.choices[0].message.content or ""}
        db.commit()
    except Exception as exc:
        db.rollback()
        task = db.get(AgentTask, task_id)
        if task:
            task.status = "failed"
            task.error = type(exc).__name__
            db.commit()
        raise
    finally:
        db.close()

def main():
    params = pika.URLParameters(settings.rabbitmq_url)
    connection = pika.BlockingConnection(params)
    channel = connection.channel()
    channel.queue_declare(queue=QUEUE, durable=True)
    channel.basic_qos(prefetch_count=1)
    def callback(ch, method, properties, body):
        try:
            process(json.loads(body)["task_id"])
        except Exception:
            log.exception("Task failed")
            # Requeue once; production should count attempts and route poison messages to DLQ.
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)
        else:
            ch.basic_ack(delivery_tag=method.delivery_tag)
    channel.basic_consume(queue=QUEUE, on_message_callback=callback)
    log.info("Worker waiting on %s", QUEUE)
    channel.start_consuming()

if __name__ == "__main__":
    main()
