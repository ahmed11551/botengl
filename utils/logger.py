import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

_configured: bool = False


def _configure_root_logger(log_path: str = "logs/app.log") -> None:
    global _configured
    if _configured:
        return

    Path(log_path).parent.mkdir(parents=True, exist_ok=True)
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    file_handler = RotatingFileHandler(
        log_path, maxBytes=5_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(file_handler)
    root.addHandler(console_handler)

    _configured = True


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """
    Возвращает именованный логгер, гарантируя единообразную конфигурацию
    (файл + консоль) во всех модулях.
    """
    _configure_root_logger()
    return logging.getLogger(name)
