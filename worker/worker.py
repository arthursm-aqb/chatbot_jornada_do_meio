"""Consumidor RabbitMQ (Worker) para geração assíncrona no Google Colab."""
import json
import time

import pika
import requests

from settings import STYLE_SUFFIXES, WorkerConfig, load_config


def notify_backend(config: WorkerConfig, job_id: str, payload: dict, logger) -> None:
    url = f"{config.backend_url.rstrip('/')}/api/internal/jobs/{job_id}/update/"
    headers = {"X-Worker-Secret": config.worker_secret, "Content-Type": "application/json"}
    resp = requests.post(url, json=payload, headers=headers, timeout=30)
    if resp.status_code >= 400:
        logger.warning("Backend retornou HTTP %s para job %s: %s", resp.status_code, job_id, resp.text[:200])


def call_colab_api(config: WorkerConfig, prompt: str, negative_prompt: str, style: str, media_type: str) -> dict:
    styled_prompt = f"{prompt}, {STYLE_SUFFIXES.get(style, STYLE_SUFFIXES['cinematic'])}"
    url = f"{config.colab_url.rstrip('/')}/generate"
    timeout = 360 if media_type == "video" else 120
    resp = requests.post(
        url,
        json={
            "prompt": styled_prompt,
            "negative_prompt": negative_prompt,
            "media_type": media_type,
        },
        timeout=timeout,
    )
    resp.raise_for_status()
    return resp.json()


def process_message(config: WorkerConfig, logger, ch, method, properties, body) -> None:
    start_time = time.perf_counter()
    try:
        data = json.loads(body.decode("utf-8"))
    except Exception as exc:
        logger.error("Mensagem JSON inválida (descartada): %s", exc)
        ch.basic_ack(delivery_tag=method.delivery_tag)
        return

    job_id = data.get("job_id")
    username = data.get("username", "desconhecido")
    prompt = data.get("prompt", "")
    negative_prompt = data.get("negative_prompt", "")
    media_type = data.get("media_type", "image")
    style = data.get("style", "cinematic")

    logger.info(
        "MENSAGEM RECEBIDA | tag=%s | tipo=%s | job_id=%s | user=%s | style=%s | prompt=%r",
        method.delivery_tag,
        media_type,
        job_id,
        username,
        style,
        prompt[:70],
    )

    try:
        notify_backend(
            config,
            job_id,
            {"status": "PROCESSING", "worker_id": config.worker_name},
            logger,
        )

        logger.info("Enviando prompt (%s) para GPU no Google Colab...", media_type)
        result = call_colab_api(config, prompt, negative_prompt, style, media_type)

        update_payload = {"status": "COMPLETED", "worker_id": config.worker_name}
        if result.get("video_base64"):
            update_payload["video_base64"] = result["video_base64"]
        if result.get("image_base64"):
            update_payload["image_base64"] = result["image_base64"]

        notify_backend(config, job_id, update_payload, logger)

        elapsed = time.perf_counter() - start_time
        ch.basic_ack(delivery_tag=method.delivery_tag)
        logger.info("CONCLUÍDO & ACK ENVIADO | job_id=%s | tempo=%.2fs", job_id, elapsed)

    except KeyboardInterrupt:
        logger.warning(
            "INTERROMPIDO DURANTE PROCESSAMENTO! Reenfileirando job_id=%s (NACK requeue=True)...",
            job_id,
        )
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
        raise

    except Exception as exc:
        logger.error("Falha ao processar job_id=%s: %s", job_id, exc)
        try:
            notify_backend(
                config,
                job_id,
                {"status": "FAILED", "worker_id": config.worker_name, "error_message": str(exc)},
                logger,
            )
        except Exception:
            pass
        ch.basic_ack(delivery_tag=method.delivery_tag)


def main() -> None:
    config, logger = load_config()

    logger.info("Consumidor iniciado | id=%s | fila=%s", config.worker_name, config.queue_name)
    logger.info("Broker: %s | Colab: %s", config.rabbitmq_url, config.colab_url)

    while True:
        connection = None
        try:
            params = pika.URLParameters(config.rabbitmq_url)
            params.heartbeat = config.heartbeat
            connection = pika.BlockingConnection(params)
            channel = connection.channel()

            channel.queue_declare(queue=config.queue_name, durable=True)
            channel.basic_qos(prefetch_count=1)

            channel.basic_consume(
                queue=config.queue_name,
                on_message_callback=lambda ch, method, props, body: process_message(
                    config, logger, ch, method, props, body
                ),
                auto_ack=False,
            )
            logger.info("Aguardando mensagens na fila '%s'...", config.queue_name)
            channel.start_consuming()

        except KeyboardInterrupt:
            logger.warning(
                "Consumidor '%s' encerrado manualmente. Mensagens não confirmadas voltam para a fila!",
                config.worker_name,
            )
            if connection and connection.is_open:
                try:
                    connection.close()
                except Exception:
                    pass
            break
        except pika.exceptions.AMQPConnectionError as exc:
            logger.warning("RabbitMQ indisponível (%s). Reconectando em %ds...", exc, config.reconnect_delay)
            time.sleep(config.reconnect_delay)
        except Exception as exc:
            logger.error("Erro inesperado: %s. Reiniciando em %ds...", exc, config.reconnect_delay)
            time.sleep(config.reconnect_delay)


if __name__ == "__main__":
    main()
