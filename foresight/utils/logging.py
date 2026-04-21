"""Logging setup for Foresight."""

import logging
import os
import sys

def setup_logging(level="INFO", log_file=None, console=True):
    """Configure logging for the Foresight framework."""
    logger = logging.getLogger("foresight")
    logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    logger.handlers.clear()

    fmt = "%(asctime)s | %(name)s | %(levelname)s | %(message)s"
    datefmt = "%Y-%m-%d %H:%M:%S"

    if console:
        try:
            from rich.logging import RichHandler
            handler = RichHandler(rich_tracebacks=True, show_time=True, show_path=False)
            handler.setFormatter(logging.Formatter("%(message)s"))
        except ImportError:
            handler = logging.StreamHandler(sys.stdout)
            handler.setFormatter(logging.Formatter(fmt, datefmt=datefmt))
        logger.addHandler(handler)

    if log_file:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        fh = logging.FileHandler(log_file, mode="a")
        fh.setFormatter(logging.Formatter(fmt, datefmt=datefmt))
        logger.addHandler(fh)

    return logger
