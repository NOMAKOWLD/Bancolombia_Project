import logging
from logging.handlers import RotatingFileHandler
import os


def configure_logging():
    """Centralized logging """
    log_level = os.getenv('LOG_LEVEL', 'INFO').upper()
    numeric_level = getattr(logging, log_level, logging.INFO)

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    # Clear existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # Console handler (always enabled)
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    # File handler
    if os.getenv('LOG_TO_FILE', '0') == '1':
        root_logger.info("Logging to file is enabled")
        log_file = os.getenv('LOG_FILE', 'app.log')
        max_bytes = int(os.getenv('LOG_MAX_BYTES', '10485760'))  # 10MB
        backup_count = int(os.getenv('LOG_BACKUP_COUNT', '5'))

        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count
        )
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)

    # Configure Flask logger propagation
    flask_logger = logging.getLogger('flask')
    flask_logger.propagate = True

    root_logger.info("Logging configured at %s level", log_level)
    return root_logger
