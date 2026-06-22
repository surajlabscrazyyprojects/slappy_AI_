import logging
from logging.handlers import RotatingFileHandler
import os

def setup_logger(name: str, log_file: str = "neo_assistant.log", level=logging.INFO):
    os.makedirs("logs", exist_ok=True)
    log_path = os.path.join("logs", log_file)
    logger = logging.getLogger(name)
    logger.setLevel(level)
    if not logger.handlers:
        f_handler = RotatingFileHandler(log_path, maxBytes=5*1024*1024, backupCount=3)
        f_format = logging.Formatter('%(asctime)s | %(levelname)s | %(module)s | %(message)s')
        f_handler.setFormatter(f_format)
        c_handler = logging.StreamHandler()
        c_format = logging.Formatter('%(levelname)s: %(message)s')
        c_handler.setFormatter(c_format)
        logger.addHandler(f_handler)
        logger.addHandler(c_handler)
    return logger

logger = setup_logger("NeoAssistant")
