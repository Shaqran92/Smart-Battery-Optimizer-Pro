"""
Crash Recovery and Session State Management
Provides automatic state saving and recovery on startup
"""
import json
import logging
import os
import atexit
import signal
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
import traceback

logger = logging.getLogger(__name__)


class CrashRecovery:
    """Manages application state persistence for crash recovery"""
    
    def __init__(self, app_name: str = "BatteryOptimizer"):
        self.app_name = app_name
        self.state_dir = Path.home() / f".{app_name.lower()}"
        self.state_file = self.state_dir / "session_state.json"
        self.crash_file = self.state_dir / "crash_report.json"
        
        # Ensure directory exists
        self.state_dir.mkdir(parents=True, exist_ok=True)
        
        # Current session state
        self._state: Dict[str, Any] = {}
        self._dirty = False
        
        # Register cleanup handlers
        atexit.register(self._on_clean_exit)
        
        try:
            signal.signal(signal.SIGTERM, self._signal_handler)
            signal.signal(signal.SIGINT, self._signal_handler)
        except Exception:
            pass  # Signal handling may not work on all platforms
            
    def _signal_handler(self, signum, frame):
        """Handle termination signals"""
        logger.info(f"Received signal {signum}, saving state...")
        self.save_state()
        
    def _on_clean_exit(self):
        """Called on normal application exit"""
        self.save_state()
        # Remove crash indicator on clean exit
        if self.crash_file.exists():
            try:
                self.crash_file.unlink()
            except Exception:
                pass
    
    def had_crash(self) -> bool:
        """Check if the previous session crashed"""
        return self.crash_file.exists()
    
    def get_crash_info(self) -> Optional[Dict[str, Any]]:
        """Get information about the last crash"""
        if not self.crash_file.exists():
            return None
        try:
            with open(self.crash_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to read crash info: {e}")
            return None
    
    def clear_crash_info(self):
        """Clear crash information after recovery"""
        if self.crash_file.exists():
            try:
                self.crash_file.unlink()
            except Exception:
                pass
    
    def save_state(self):
        """Save current session state"""
        if not self._dirty and self.state_file.exists():
            return
            
        try:
            state_data = {
                "timestamp": datetime.now().isoformat(),
                "app_name": self.app_name,
                "state": self._state
            }
            
            with open(self.state_file, 'w') as f:
                json.dump(state_data, f, indent=2)
                
            self._dirty = False
            logger.debug("Session state saved")
            
        except Exception as e:
            logger.error(f"Failed to save session state: {e}")
    
    def load_state(self) -> Dict[str, Any]:
        """Load previous session state"""
        if not self.state_file.exists():
            return {}
            
        try:
            with open(self.state_file, 'r') as f:
                data = json.load(f)
                self._state = data.get("state", {})
                return self._state
                
        except Exception as e:
            logger.error(f"Failed to load session state: {e}")
            return {}
    
    def set(self, key: str, value: Any):
        """Set a state value"""
        self._state[key] = value
        self._dirty = True
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a state value"""
        return self._state.get(key, default)
    
    def delete(self, key: str):
        """Delete a state value"""
        if key in self._state:
            del self._state[key]
            self._dirty = True
    
    def record_crash(self, exception: Exception):
        """Record crash information for later analysis"""
        try:
            crash_info = {
                "timestamp": datetime.now().isoformat(),
                "exception_type": type(exception).__name__,
                "exception_message": str(exception),
                "traceback": traceback.format_exc(),
                "state_snapshot": self._state
            }
            
            with open(self.crash_file, 'w') as f:
                json.dump(crash_info, f, indent=2)
                
            logger.info("Crash information recorded")
            
        except Exception as e:
            logger.error(f"Failed to record crash: {e}")


class InputValidator:
    """Validates user input for safety and correctness"""
    
    @staticmethod
    def validate_percentage(value: Any, name: str = "value") -> int:
        """Validate a percentage value (0-100)"""
        try:
            val = int(value)
            if 0 <= val <= 100:
                return val
            raise ValueError(f"{name} must be between 0 and 100")
        except (TypeError, ValueError) as e:
            raise ValueError(f"Invalid {name}: {e}")
    
    @staticmethod
    def validate_positive_int(value: Any, name: str = "value", 
                              max_value: Optional[int] = None) -> int:
        """Validate a positive integer"""
        try:
            val = int(value)
            if val < 0:
                raise ValueError(f"{name} must be positive")
            if max_value is not None and val > max_value:
                raise ValueError(f"{name} must be at most {max_value}")
            return val
        except (TypeError, ValueError) as e:
            raise ValueError(f"Invalid {name}: {e}")
    
    @staticmethod
    def validate_path(path: str, must_exist: bool = False) -> Path:
        """Validate a file path"""
        try:
            p = Path(path)
            if must_exist and not p.exists():
                raise ValueError(f"Path does not exist: {path}")
            return p
        except Exception as e:
            raise ValueError(f"Invalid path: {e}")
    
    @staticmethod
    def validate_choice(value: Any, choices: list, name: str = "value") -> Any:
        """Validate value is one of allowed choices"""
        if value not in choices:
            raise ValueError(f"{name} must be one of: {choices}")
        return value
    
    @staticmethod
    def sanitize_string(value: str, max_length: int = 255) -> str:
        """Sanitize a string input"""
        if not isinstance(value, str):
            value = str(value)
        # Remove potentially dangerous characters
        value = value.strip()
        value = value.replace('\x00', '')
        # Truncate if too long
        if len(value) > max_length:
            value = value[:max_length]
        return value


# Global crash recovery instance
crash_recovery = CrashRecovery()
validator = InputValidator()
