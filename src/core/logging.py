# Core Utilities - Structured Logging

import json
import logging
import sys
from datetime import UTC, datetime
from pathlib import Path


class StructuredFormatter(logging.Formatter):
    """
    Structured log formatter with JSON output support.
    Provides consistent, parseable log output for production monitoring.
    """

    def __init__(self, json_output: bool = False):
        super().__init__()
        self.json_output = json_output

    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # Add extra fields
        for key, value in record.__dict__.items():
            if key not in (
                "name",
                "msg",
                "args",
                "created",
                "filename",
                "funcName",
                "levelname",
                "levelno",
                "lineno",
                "module",
                "msecs",
                "pathname",
                "process",
                "processName",
                "relativeCreated",
                "stack_info",
                "thread",
                "threadName",
                "exc_info",
                "exc_text",
                "message",
                "taskName",
            ):
                log_data[key] = value

        if self.json_output:
            return json.dumps(log_data, default=str)

        # Human-readable format
        level_colors = {
            "DEBUG": "\033[36m",  # Cyan
            "INFO": "\033[32m",  # Green
            "WARNING": "\033[33m",  # Yellow
            "ERROR": "\033[31m",  # Red
            "CRITICAL": "\033[35m",  # Magenta
        }
        reset = "\033[0m"
        color = level_colors.get(record.levelname, "")

        formatted = f"{log_data['timestamp']} {color}[{record.levelname:8}]{reset} {record.name}: {record.getMessage()}"

        if record.exc_info:
            formatted += f"\n{log_data['exception']}"

        return formatted


class LoggerFactory:
    """
    Factory for creating consistent loggers across the application.
    """

    _initialized = False
    _log_dir: Path | None = None
    _log_level: int = logging.INFO

    @classmethod
    def setup(
        cls,
        log_dir: Path | None = None,
        log_level: int = logging.INFO,
        json_logs: bool = False,
        console_output: bool = True,
        file_output: bool = True,
    ):
        """
        Initialize logging for the application.
        Should be called once at application startup.
        """
        if cls._initialized:
            return

        cls._log_level = log_level
        cls._log_dir = log_dir or Path.home() / ".battery_optimizer" / "logs"
        cls._log_dir.mkdir(parents=True, exist_ok=True)

        # Root logger configuration
        root_logger = logging.getLogger()
        root_logger.setLevel(log_level)

        # Clear existing handlers
        root_logger.handlers.clear()

        # Console handler
        if console_output:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setFormatter(StructuredFormatter(json_output=False))
            console_handler.setLevel(log_level)
            root_logger.addHandler(console_handler)

        # File handler
        if file_output:
            log_file = (
                cls._log_dir
                / f"battery_optimizer_{datetime.now().strftime('%Y%m%d')}.log"
            )
            file_handler = logging.FileHandler(log_file, encoding="utf-8")
            file_handler.setFormatter(StructuredFormatter(json_output=json_logs))
            file_handler.setLevel(log_level)
            root_logger.addHandler(file_handler)

        # Error file handler (separate file for errors)
        error_file = cls._log_dir / "errors.log"
        error_handler = logging.FileHandler(error_file, encoding="utf-8")
        error_handler.setFormatter(StructuredFormatter(json_output=True))
        error_handler.setLevel(logging.ERROR)
        root_logger.addHandler(error_handler)

        cls._initialized = True

        # Log startup
        logger = logging.getLogger("core.logging")
        logger.info(
            "Logging initialized",
            extra={
                "log_dir": str(cls._log_dir),
                "log_level": logging.getLevelName(log_level),
            },
        )

    @classmethod
    def get_logger(cls, name: str) -> logging.Logger:
        """Get a logger with the given name."""
        if not cls._initialized:
            cls.setup()
        return logging.getLogger(name)

    @classmethod
    def cleanup_old_logs(cls, days: int = 7):
        """Remove log files older than specified days."""
        if not cls._log_dir:
            return

        cutoff = datetime.now().timestamp() - (days * 24 * 60 * 60)

        for log_file in cls._log_dir.glob("*.log"):
            if log_file.stat().st_mtime < cutoff:
                try:
                    log_file.unlink()
                except OSError:
                    logging.getLogger(__name__).warning(
                        "Could not remove old log %s", log_file, exc_info=True
                    )


def get_logger(name: str) -> logging.Logger:
    """Convenience function to get a logger."""
    return LoggerFactory.get_logger(name)


# Exception classes
class BatteryOptimizerError(Exception):
    """Base exception for Battery Optimizer."""


class DatabaseError(BatteryOptimizerError):
    """Database operation error."""


class OptimizationError(BatteryOptimizerError):
    """Optimization operation error."""


class PredictionError(BatteryOptimizerError):
    """ML prediction error."""


class ConfigurationError(BatteryOptimizerError):
    """Configuration error."""
