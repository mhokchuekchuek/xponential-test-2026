"""Logging helpers."""

import logging
from typing import Literal


def get_logger(name: str) -> logging.Logger:
    """Return a logger by name."""
    return logging.getLogger(name)


def setup_logging(
    level: str = "INFO",
    format_type: Literal["json", "text"] = "text",
) -> None:
    """Configure application logging."""
    if format_type != "text":
        raise ValueError("Only text logging is supported for now")

    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
