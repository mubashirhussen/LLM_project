"""Centralised logging configuration for the Ingestion Firewall backend."""

import logging
import sys

LOG_FORMAT = (
    "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
)


def get_logger(name: str) -> logging.Logger:
    """Return a named logger with a consistent format.

    Calling this multiple times with the same *name* returns the same logger
    instance (standard ``logging`` behaviour), so handlers are only attached
    once.
    """
    logger = logging.getLogger(name)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter(LOG_FORMAT))
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)

    return logger
