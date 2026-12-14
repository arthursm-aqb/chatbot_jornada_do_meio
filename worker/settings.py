"""Configurações, carregamento de .env, argumentos CLI e logger do Worker."""
import argparse
import logging
import os
import sys
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")
load_dotenv(Path(__file__).resolve().parent / ".env")

STYLE_SUFFIXES = {
    "cinematic": "cinematic lighting, dramatic atmosphere, ultra detailed, 8k, film still",
    "photorealistic": "photorealistic, 85mm lens, sharp focus, natural lighting, high resolution",
    "anime": "anime key visual, vibrant colors, studio quality illustration, clean lineart",
    "cyberpunk": "cyberpunk city, neon lights, rain reflections, futuristic, blade runner style",
    "oil_painting": "classical oil painting, rich brushstrokes, museum quality, fine art",
    "3d_render": "octane 3d render, volumetric lighting, unreal engine 5, highly detailed",
}


@dataclass(frozen=True)
class WorkerConfig:
    worker_name: str
    colab_url: str
    rabbitmq_url: str
    queue_name: str
    backend_url: str
    worker_secret: str
    heartbeat: int = 60
    reconnect_delay: int = 3


def setup_logger(worker_name: str) -> logging.Logger:
    logger = logging.getLogger(worker_name)
    logger.setLevel(logging.INFO)
    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter(
        fmt=f"[%(asctime)s] [{worker_name}] %(levelname)s: %(message)s",
        datefmt="%H:%M:%S",
    )
    handler.setFormatter(formatter)
    logger.handlers.clear()
    logger.addHandler(handler)
    return logger


def load_config() -> tuple[WorkerConfig, logging.Logger]:
    parser = argparse.ArgumentParser(
        description="Consumidor MOM para geração de imagens/vídeos (Google Colab GPU)."
    )
    parser.add_argument(
        "--name",
        default=os.getenv("WORKER_ID", f"worker-{os.getpid()}"),
        help="Identificador deste consumidor (ex: worker-1)",
    )
    parser.add_argument(
        "--colab-url",
        default=os.getenv("COLAB_API_URL", ""),
        help="URL pública da API no Google Colab (gerada pelo cloudflared)",
    )
    args = parser.parse_args()

    config = WorkerConfig(
        worker_name=args.name,
        colab_url=args.colab_url.strip(),
        rabbitmq_url=os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/"),
        queue_name=os.getenv("RABBITMQ_QUEUE", "image_generation_jobs"),
        backend_url=os.getenv("BACKEND_URL", "http://localhost:8000"),
        worker_secret=os.getenv("WORKER_SHARED_SECRET", "mom-worker-secret-2026"),
    )
    logger = setup_logger(config.worker_name)

    if not config.colab_url:
        logger.error(
            "URL do Google Colab não informada! Defina COLAB_API_URL no .env ou passe --colab-url https://xxxx.trycloudflare.com"
        )
        sys.exit(1)

    return config, logger
