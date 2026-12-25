"""Structured JSON logging: one JSON object per line."""
import json
import logging
import os
import sys
from datetime import datetime, timezone

EXTRA_FIELDS = ("method", "path", "status", "duration_ms", "detail")


class JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {
            "time": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname.lower(),
            "service": "unit-converter",
            "student_id": os.getenv("STUDENT_ID", "unknown"),
            "message": record.getMessage(),
        }
        for field in EXTRA_FIELDS:
            if hasattr(record, field):
                entry[field] = getattr(record, field)
        if record.exc_info:
            entry["exception"] = self.formatException(record.exc_info)
        return json.dumps(entry)


def configure_logging():
    logger = logging.getLogger("unit-converter")
    logger.setLevel(os.getenv("LOG_LEVEL", "INFO"))
    logger.propagate = False
    logger.handlers.clear()

    handlers = [logging.StreamHandler(sys.stdout)]
    log_file = os.getenv("LOG_FILE")  # Grafana Alloy reads this file and ships it to Loki
    if log_file:
        handlers.append(logging.FileHandler(log_file))
    for handler in handlers:
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
    return logger
