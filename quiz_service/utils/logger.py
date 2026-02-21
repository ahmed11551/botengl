import sys
import os
from loguru import logger
from datetime import datetime
import json

# Remove default handler
logger.remove()

# Create logs directory if it doesn't exist
log_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'logs')
os.makedirs(log_dir, exist_ok=True)

def format_extra(record):
    """Format extra data for logging"""
    if record["extra"]:
        try:
            return "\n" + json.dumps(record["extra"], indent=2, ensure_ascii=False)
        except:
            return str(record["extra"])
    return ""

# Add colorized output to console
logger.add(
    sys.stderr,
    format="<level>{level: <8}</level> | <cyan>{time:HH:mm:ss}</cyan> | <level>{message}</level> {extra}",
    level="INFO",
    colorize=True
)

# Add JSON file output with rotation
logger.add(
    os.path.join(log_dir, "quiz.log"),
    rotation="100 MB",
    retention="1 week",
    compression="zip",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message} {extra}",
    level="DEBUG",
    encoding="utf-8",
    backtrace=True,
    diagnose=True
)

def get_logger():
    return logger
