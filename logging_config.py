import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_LOG_DIR = PROJECT_ROOT / "logs"
LOG_FILE_NAME = "jobhunt.log"
LOG_FORMAT = "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"
DEFAULT_MAX_BYTES = 1_000_000
DEFAULT_BACKUP_COUNT = 3

_JOBHUNT_HANDLER_ATTR = "_jobhunt_handler"


def configure_logging(
    level=logging.INFO,
    log_dir=None,
    max_bytes=DEFAULT_MAX_BYTES,
    backup_count=DEFAULT_BACKUP_COUNT,
    force=False,
):
    """Configure console and rotating file logging.

    Creates the log directory automatically and is safe to call repeatedly.
    """
    target_dir = Path(log_dir) if log_dir is not None else DEFAULT_LOG_DIR
    target_dir.mkdir(parents=True, exist_ok=True)
    log_path = target_dir / LOG_FILE_NAME

    root_logger = logging.getLogger()
    root_logger.setLevel(level)

    existing_handlers = [
        handler
        for handler in root_logger.handlers
        if getattr(handler, _JOBHUNT_HANDLER_ATTR, False)
    ]

    if existing_handlers and not force:
        return root_logger

    for handler in existing_handlers:
        root_logger.removeHandler(handler)
        handler.close()

    formatter = logging.Formatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(level)
    setattr(console_handler, _JOBHUNT_HANDLER_ATTR, True)

    file_handler = RotatingFileHandler(
        log_path,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(level)
    setattr(file_handler, _JOBHUNT_HANDLER_ATTR, True)

    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)

    return root_logger
