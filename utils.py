import json
import logging
import os
from pathlib import Path
from typing import Any, Callable, Dict, Optional

import yaml
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential


def setup_logging(level: str = "INFO", logfile: Optional[str] = None) -> None:
    log_level = getattr(logging, level.upper(), logging.INFO)
    handlers = [logging.StreamHandler()]
    if logfile:
        handlers.append(logging.FileHandler(logfile, encoding="utf-8"))
    logging.basicConfig(
        level=log_level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=handlers,
    )


def load_yaml(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_json(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def scaled_coordinates(x: float, y: float, current: tuple[int, int], anchor: tuple[int, int]) -> tuple[int, int]:
    ax, ay = anchor
    cx, cy = current
    return int(x * cx / ax), int(y * cy / ay)


def build_retry(attempts: int, backoff: float) -> Callable:
    return retry(
        reraise=True,
        retry=retry_if_exception_type(Exception),
        stop=stop_after_attempt(attempts),
        wait=wait_exponential(multiplier=backoff, min=1),
    )


def ensure_env(var: str) -> str:
    val = os.getenv(var)
    if not val:
        raise RuntimeError(f"Missing required environment variable: {var}")
    return val


def project_root() -> Path:
    return Path(__file__).resolve().parent
