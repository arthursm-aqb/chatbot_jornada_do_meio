import json
import logging
import pika
from django.conf import settings

logger = logging.getLogger("studio.rabbitmq")


def _get_connection() -> pika.BlockingConnection:
    params = pika.URLParameters(settings.RABBITMQ_URL)
    params.socket_timeout = 5
    params.blocked_connection_timeout = 5
    return pika.BlockingConnection(params)


def publish_generation_job(payload: dict) -> None:
    """Publica um job de geração de imagem na fila do RabbitMQ."""
    connection = _get_connection()
    try:
        channel = connection.channel()
        channel.queue_declare(queue=settings.RABBITMQ_QUEUE, durable=True)

        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        channel.basic_publish(
            exchange="",
            routing_key=settings.RABBITMQ_QUEUE,
            body=body,
            properties=pika.BasicProperties(
                delivery_mode=pika.DeliveryMode.Persistent,
                content_type="application/json",
            ),
        )
        logger.info(
            "[PRODUCER] Mensagem enfileirada | fila=%s | job_id=%s | user=%s | style=%s | prompt=%r",
            settings.RABBITMQ_QUEUE,
            payload.get("job_id"),
            payload.get("username"),
            payload.get("style"),
            payload.get("prompt", "")[:60],
        )
    finally:
        if connection.is_open:
            connection.close()


def get_queue_status() -> dict:
    """Consulta quantidade de mensagens pendentes e consumidores ativos no broker."""
    try:
        connection = _get_connection()
        try:
            channel = connection.channel()
            result = channel.queue_declare(queue=settings.RABBITMQ_QUEUE, durable=True)
            return {
                "connected": True,
                "broker": "RabbitMQ",
                "paradigm": "Message Queue",
                "queue": settings.RABBITMQ_QUEUE,
                "messages_ready": result.method.message_count,
                "active_consumers": result.method.consumer_count,
            }
        finally:
            if connection.is_open:
                connection.close()
    except Exception as exc:
        logger.warning("[PRODUCER] Broker RabbitMQ indisponível: %s", exc)
        return {
            "connected": False,
            "broker": "RabbitMQ",
            "paradigm": "Message Queue",
            "queue": settings.RABBITMQ_QUEUE,
            "messages_ready": 0,
            "active_consumers": 0,
            "error": str(exc),
        }
