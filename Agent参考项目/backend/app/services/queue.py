import json
import pika
from app.core.config import settings

QUEUE = "agent.tasks"

def publish_task(task_id: str) -> None:
    params = pika.URLParameters(settings.rabbitmq_url)
    connection = pika.BlockingConnection(params)
    try:
        channel = connection.channel()
        channel.queue_declare(queue=QUEUE, durable=True)
        channel.confirm_delivery()
        channel.basic_publish(exchange="", routing_key=QUEUE,
                              body=json.dumps({"task_id": task_id}),
                              properties=pika.BasicProperties(delivery_mode=2,
                                  content_type="application/json"), mandatory=True)
    finally:
        connection.close()
