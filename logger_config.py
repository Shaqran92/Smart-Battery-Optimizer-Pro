import logging
from logging.handlers import RotatingFileHandler
import sys
from pathlib import Path
from config import config

class LoggerConfig:
    """Configure application logging with rotation"""
    
    def __init__(self):
        self.log_dir = Path.home() / ".battery_optimizer" / "logs"
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.log_file = self.log_dir / "battery_optimizer.log"
        self.setup_logging()
    
    def setup_logging(self):
        """Setup logging with rotation and multiple handlers"""
        # Get log level from config
        log_level = getattr(logging, config.get("logging", "level", default="INFO"))
        max_bytes = config.get("logging", "max_file_size", default=10485760)
        backup_count = config.get("logging", "backup_count", default=5)
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(log_level)
        
        # Remove existing handlers
        root_logger.handlers.clear()
        
        # File handler with rotation
        file_handler = RotatingFileHandler(
            self.log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(log_level)
        file_handler.setFormatter(formatter)
        root_logger.addHandler(file_handler)
        
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.WARNING)
        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)
        
        # Error file handler
        error_handler = RotatingFileHandler(
            self.log_dir / "errors.log",
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(formatter)
        root_logger.addHandler(error_handler)
        
        logging.info("Logging system initialized")
    
    def get_logger(self, name):
        """Get a logger instance"""
        return logging.getLogger(name)

# Initialize logging
logger_config = LoggerConfig()
logger = logger_config.get_logger(__name__)