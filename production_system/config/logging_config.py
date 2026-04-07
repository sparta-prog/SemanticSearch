"""
Production Logging Configuration
Centralized logging setup for the question retrieval system
"""

import logging
import logging.handlers
import os
import sys
from datetime import datetime
from pathlib import Path


class ProductionLogger:
    """
    Production-grade logging setup with:
    - Multiple log levels (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    - File rotation (prevents disk space issues)
    - Structured logging with context
    - Console and file outputs
    - Error tracking
    """
    
    def __init__(self, 
                 app_name: str = "question_retrieval",
                 log_dir: str = "logs",
                 log_level: str = "INFO"):
        """
        Initialize production logging
        
        Args:
            app_name: Application name for log files
            log_dir: Directory to store log files
            log_level: Minimum log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        """
        self.app_name = app_name
        self.log_dir = Path(log_dir)
        self.log_level = getattr(logging, log_level.upper())
        
        # Create logs directory
        self.log_dir.mkdir(exist_ok=True)
        
        # Setup loggers
        self.setup_logging()
    
    def setup_logging(self):
        """Configure all loggers and handlers"""
        
        # Create formatters
        detailed_formatter = logging.Formatter(
            fmt='%(asctime)s | %(name)s | %(levelname)s | %(funcName)s:%(lineno)d | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        simple_formatter = logging.Formatter(
            fmt='%(asctime)s | %(levelname)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # 1. CONSOLE HANDLER (for development/debugging)
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(simple_formatter)
        
        # 2. ROTATING FILE HANDLER - Application logs
        # Rotates when file reaches 10MB, keeps 5 backup files
        app_log_file = self.log_dir / f"{self.app_name}.log"
        app_file_handler = logging.handlers.RotatingFileHandler(
            app_log_file,
            maxBytes=10*1024*1024,  # 10 MB
            backupCount=5,
            encoding='utf-8'
        )
        app_file_handler.setLevel(logging.DEBUG)
        app_file_handler.setFormatter(detailed_formatter)
        
        # 3. ERROR FILE HANDLER - Errors only
        error_log_file = self.log_dir / f"{self.app_name}_errors.log"
        error_file_handler = logging.handlers.RotatingFileHandler(
            error_log_file,
            maxBytes=10*1024*1024,  # 10 MB
            backupCount=5,
            encoding='utf-8'
        )
        error_file_handler.setLevel(logging.ERROR)
        error_file_handler.setFormatter(detailed_formatter)
        
        # 4. TIMED ROTATING HANDLER - Daily logs
        # Creates new log file each day, keeps 30 days
        daily_log_file = self.log_dir / f"{self.app_name}_daily.log"
        daily_handler = logging.handlers.TimedRotatingFileHandler(
            daily_log_file,
            when='midnight',
            interval=1,
            backupCount=30,
            encoding='utf-8'
        )
        daily_handler.setLevel(logging.INFO)
        daily_handler.setFormatter(detailed_formatter)
        
        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(self.log_level)
        
        # Remove existing handlers to avoid duplicates
        root_logger.handlers.clear()
        
        # Add all handlers
        root_logger.addHandler(console_handler)
        root_logger.addHandler(app_file_handler)
        root_logger.addHandler(error_file_handler)
        root_logger.addHandler(daily_handler)
        
        # Log startup
        logging.info(f"Logging initialized for {self.app_name}")
        logging.info(f"Log directory: {self.log_dir.absolute()}")
        logging.info(f"Log level: {logging.getLevelName(self.log_level)}")
    
    @staticmethod
    def get_logger(name: str) -> logging.Logger:
        """
        Get a logger for a specific module
        
        Usage:
            logger = ProductionLogger.get_logger(__name__)
            logger.info("This is an info message")
        
        Args:
            name: Logger name (usually __name__ of the module)
        
        Returns:
            Configured logger instance
        """
        return logging.getLogger(name)


def log_function_call(func):
    """
    Decorator to log function calls with parameters and execution time
    
    Usage:
        @log_function_call
        def my_function(arg1, arg2):
            return result
    """
    import functools
    import time
    
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        logger = logging.getLogger(func.__module__)
        
        # Log function entry
        logger.debug(f"Calling {func.__name__}(args={args}, kwargs={kwargs})")
        
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            execution_time = time.time() - start_time
            
            # Log successful completion
            logger.debug(f"{func.__name__} completed in {execution_time:.3f}s")
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            
            # Log failure
            logger.error(
                f"{func.__name__} failed after {execution_time:.3f}s: {str(e)}",
                exc_info=True
            )
            raise
    
    return wrapper


def log_exceptions(func):
    """
    Decorator to catch and log exceptions
    
    Usage:
        @log_exceptions
        def risky_function():
            # code that might fail
    """
    import functools
    
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        logger = logging.getLogger(func.__module__)
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(
                f"Exception in {func.__name__}: {str(e)}",
                exc_info=True,
                extra={
                    'function': func.__name__,
                    'args': args,
                    'kwargs': kwargs
                }
            )
            raise
    
    return wrapper


# Example usage and testing
if __name__ == "__main__":
    # Initialize logging
    prod_logger = ProductionLogger(
        app_name="question_retrieval",
        log_level="DEBUG"
    )
    
    # Get logger for this module
    logger = ProductionLogger.get_logger(__name__)
    
    # Test different log levels
    logger.debug("This is a DEBUG message - detailed info for developers")
    logger.info("This is an INFO message - general information")
    logger.warning("This is a WARNING message - something unexpected")
    logger.error("This is an ERROR message - something went wrong")
    logger.critical("This is a CRITICAL message - system failure")
    
    # Test with exception
    try:
        raise ValueError("Example error for testing")
    except Exception as e:
        logger.error("Caught an exception", exc_info=True)
    
    # Test decorator
    @log_function_call
    def example_function(x, y):
        """Example function with logging"""
        logger.info(f"Processing {x} and {y}")
        return x + y
    
    result = example_function(5, 3)
    logger.info(f"Result: {result}")
    
    print(f"\nLogs written to: {prod_logger.log_dir.absolute()}")
