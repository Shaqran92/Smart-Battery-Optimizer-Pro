"""
Thread Pool Utilities for Background Operations
Provides QThreadPool-based workers for non-blocking system queries
"""
import logging
from typing import Callable, Any, Optional
from PyQt6.QtCore import QRunnable, QThreadPool, pyqtSignal, QObject

logger = logging.getLogger(__name__)


class WorkerSignals(QObject):
    """Signals for worker threads"""
    finished = pyqtSignal()
    error = pyqtSignal(str)
    result = pyqtSignal(object)
    progress = pyqtSignal(int)


class BackgroundWorker(QRunnable):
    """
    Worker thread for running background tasks.
    Uses QRunnable for QThreadPool compatibility.
    """
    
    def __init__(self, fn: Callable, *args, **kwargs):
        super().__init__()
        self.fn = fn
        self.args = args
        self.kwargs = kwargs
        self.signals = WorkerSignals()
        self.setAutoDelete(True)
        
    def run(self):
        """Execute the worker function"""
        try:
            result = self.fn(*self.args, **self.kwargs)
            self.signals.result.emit(result)
        except Exception as e:
            logger.error(f"Worker error: {e}")
            self.signals.error.emit(str(e))
        finally:
            self.signals.finished.emit()


class ThreadPoolManager:
    """Manager for application thread pool"""
    
    _instance: Optional['ThreadPoolManager'] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self._pool = QThreadPool.globalInstance()
        self._pool.setMaxThreadCount(4)  # Limit concurrent threads
        logger.info(f"Thread pool initialized with {self._pool.maxThreadCount()} threads")
        
    def run_async(self, fn: Callable, *args, 
                  on_complete: Optional[Callable] = None,
                  on_error: Optional[Callable] = None,
                  on_result: Optional[Callable] = None,
                  **kwargs) -> BackgroundWorker:
        """
        Run a function asynchronously in the thread pool.
        
        Args:
            fn: Function to run
            *args: Positional arguments for the function
            on_complete: Callback when task completes (no args)
            on_error: Callback on error (error_message: str)
            on_result: Callback with result (result: Any)
            **kwargs: Keyword arguments for the function
            
        Returns:
            BackgroundWorker instance
        """
        worker = BackgroundWorker(fn, *args, **kwargs)
        
        if on_complete:
            worker.signals.finished.connect(on_complete)
        if on_error:
            worker.signals.error.connect(on_error)
        if on_result:
            worker.signals.result.connect(on_result)
            
        self._pool.start(worker)
        return worker
    
    def active_thread_count(self) -> int:
        """Get number of active threads"""
        return self._pool.activeThreadCount()
    
    def wait_for_done(self, timeout_ms: int = -1) -> bool:
        """Wait for all threads to complete"""
        return self._pool.waitForDone(timeout_ms)


# Singleton instance
thread_pool = ThreadPoolManager()


def run_in_background(fn: Callable, *args, **kwargs):
    """Convenience function to run a task in the background"""
    return thread_pool.run_async(fn, *args, **kwargs)
