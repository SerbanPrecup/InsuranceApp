import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = os.getenv("LOG_DIR", "logs")
LOG_FILE = os.path.join(LOG_DIR, "app.log")


def configure_logging(level: str | int = None):
    if not os.path.exists(LOG_DIR):
        try:
            os.makedirs(LOG_DIR, exist_ok=True)
        except Exception:
            pass

    env_level = os.getenv("LOG_LEVEL")
    if level is None:
        level = env_level or "INFO"

    logging_level = (
        level
        if isinstance(level, int)
        else getattr(logging, str(level).upper(), logging.INFO)
    )

    fmt = "%(asctime)s %(levelname)s %(name)s:%(lineno)d - %(message)s"
    datefmt = "%Y-%m-%d %H:%M:%S"

    root = logging.getLogger()
    root.setLevel(logging_level)

    formatter = logging.Formatter(fmt=fmt, datefmt=datefmt)

    ch = logging.StreamHandler()
    ch.setFormatter(formatter)
    ch.setLevel(logging_level)

    try:
        fh = RotatingFileHandler(
            LOG_FILE,
            maxBytes=10 * 1024 * 1024,
            backupCount=5,
            encoding="utf-8",
        )
        fh.setFormatter(formatter)
        fh.setLevel(logging_level)
        if not any(
            isinstance(h, RotatingFileHandler)
            and getattr(h, "baseFilename", None) == fh.baseFilename
            for h in root.handlers
        ):
            root.addHandler(fh)
    except Exception:
        pass

    if not any(isinstance(h, logging.StreamHandler) for h in root.handlers):
        root.addHandler(ch)
