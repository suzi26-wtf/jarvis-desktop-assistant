from __future__ import annotations

import logging
from pathlib import Path


def configure_logging() -> None:
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    log_dir = Path("logs")
    try:
        log_dir.mkdir(exist_ok=True)
        handlers.insert(0, logging.FileHandler(log_dir / "jarvis.log", encoding="utf-8"))
    except OSError:
        pass

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=handlers,
    )
