import json
import logging
from datetime import datetime, timezone

class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for Python's built-in logging"""

    def format(self, record):
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "message": record.getMessage(),
        }

        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)

        if hasattr(record, 'run_id'):
            log_entry["run_id"] = record.run_id
        if hasattr(record, 'file'):
            log_entry["file"] = record.file
        if hasattr(record, 'duration'):
            log_entry["duration_seconds"] = record.duration
        if hasattr(record, 'status'):
            log_entry["status"] = record.status
        if hasattr(record, 'error'):
            log_entry["error"] = record.error

        return json.dumps(log_entry)

def setup_logging(log_file_path="/data/logs/pipeline.log"):
    """Setup structured JSON logging with console and file output"""
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    if logger.hasHandlers():
        logger.handlers.clear()

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(JSONFormatter())
    logger.addHandler(console_handler)

    file_handler = logging.FileHandler(log_file_path)
    file_handler.setFormatter(JSONFormatter())
    logger.addHandler(file_handler)

    return logger