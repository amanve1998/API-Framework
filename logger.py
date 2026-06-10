"""
Logging system for generation tracking and error reporting.
Maintains generation.log and error.log with statistics.
"""

import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional


class FrameworkLogger:
    """Centralized logging for the framework."""

    def __init__(self, generation_log: Path, error_log: Path, verbose: bool = True):
        """
        Initialize logger with file handlers.

        Args:
            generation_log: Path to generation log file
            error_log: Path to error log file
            verbose: Print logs to console as well
        """
        self.generation_log = generation_log
        self.error_log = error_log
        self.verbose = verbose

        # Create loggers
        self.gen_logger = logging.getLogger("generation")
        self.err_logger = logging.getLogger("error")

        self._setup_loggers()

        # Statistics
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
        self.total_rows = 0
        self.successful_rows = 0
        self.failed_rows = 0

    def _setup_loggers(self) -> None:
        """Configure logging handlers."""
        # Generation logger
        gen_handler = logging.FileHandler(self.generation_log, mode='w')
        gen_format = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        gen_handler.setFormatter(gen_format)
        self.gen_logger.addHandler(gen_handler)
        self.gen_logger.setLevel(logging.INFO)

        # Error logger
        err_handler = logging.FileHandler(self.error_log, mode='w')
        err_format = logging.Formatter(
            '%(asctime)s - [Row %(row_num)d] - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        err_handler.setFormatter(err_format)
        self.err_logger.addHandler(err_handler)
        self.err_logger.setLevel(logging.ERROR)

        # Console output for verbose mode
        if self.verbose:
            console_handler = logging.StreamHandler(sys.stdout)
            console_format = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%H:%M:%S'
            )
            console_handler.setFormatter(console_format)
            self.gen_logger.addHandler(console_handler)

    def start(self) -> None:
        """Log start of processing."""
        self.start_time = datetime.now()
        self.gen_logger.info("=" * 60)
        self.gen_logger.info("API Request Generation Started")
        self.gen_logger.info(f"Start Time: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        self.gen_logger.info("=" * 60)

    def finish(self) -> None:
        """Log end of processing with statistics."""
        self.end_time = datetime.now()
        duration = (self.end_time - self.start_time).total_seconds() if self.start_time else 0

        self.gen_logger.info("=" * 60)
        self.gen_logger.info("API Request Generation Completed")
        self.gen_logger.info(f"End Time: {self.end_time.strftime('%Y-%m-%d %H:%M:%S')}")
        self.gen_logger.info(f"Total Duration: {duration:.2f} seconds")
        self.gen_logger.info("-" * 60)
        self.gen_logger.info(f"Total Rows Processed: {self.total_rows}")
        self.gen_logger.info(f"Successful Requests: {self.successful_rows}")
        self.gen_logger.info(f"Failed Requests: {self.failed_rows}")
        if self.total_rows > 0:
            success_rate = (self.successful_rows / self.total_rows) * 100
            self.gen_logger.info(f"Success Rate: {success_rate:.2f}%")
        self.gen_logger.info("=" * 60)

    def log_progress(self, row_num: int, interval: int) -> None:
        """
        Log progress at regular intervals.

        Args:
            row_num: Current row number
            interval: Log every N rows
        """
        if row_num % interval == 0 and row_num > 0:
            self.gen_logger.info(f"Progress: {row_num} rows processed ({self.successful_rows} successful, {self.failed_rows} failed)")

    def log_error(self, row_num: int, filename: str, error_msg: str) -> None:
        """
        Log error for a specific row.

        Args:
            row_num: Row number in CSV
            filename: Generated filename
            error_msg: Error message
        """
        extra = {"row_num": row_num}
        self.err_logger.error(f"Filename: {filename} | Error: {error_msg}", extra=extra)
        self.failed_rows += 1

    def log_success(self) -> None:
        """Log successful row processing."""
        self.successful_rows += 1

    def log_info(self, message: str) -> None:
        """Log informational message."""
        self.gen_logger.info(message)

    def log_warning(self, message: str) -> None:
        """Log warning message."""
        self.gen_logger.warning(message)

    def increment_total_rows(self, count: int = 1) -> None:
        """Increment total rows counter."""
        self.total_rows += count
