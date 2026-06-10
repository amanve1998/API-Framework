"""
Configuration management for API request generation framework.
Centralizes all settings without requiring code modifications.
"""

import os
from pathlib import Path


class Config:
    """Configuration class for framework settings."""

    # Null handling strategy
    NULL_MODE = "EMPTY_STRING"  # "NULL" or "EMPTY_STRING"

    # Output format
    OUTPUT_FORMAT = "JSON"  # "JSON" or "TXT"

    # Directory structure
    PROJECT_ROOT = Path(__file__).parent
    INPUT_DIR = PROJECT_ROOT / "input"
    REQUESTS_DIR = PROJECT_ROOT / "requests"
    CONFIG_DIR = PROJECT_ROOT / "config"
    LOGS_DIR = PROJECT_ROOT / "logs"
    SRC_DIR = PROJECT_ROOT / "src"

    # Input file
    CSV_FILE = INPUT_DIR / "requests.csv"

    # Log files
    GENERATION_LOG = LOGS_DIR / "generation.log"
    ERROR_LOG = LOGS_DIR / "error.log"

    # Processing limits
    MAX_ROWS = None  # None for unlimited
    BATCH_LOG_INTERVAL = 10000  # Log progress every N rows

    # CSV settings
    CSV_ENCODING = "utf-8"
    CSV_DELIMITER = ","
    CSV_QUOTECHAR = '"'

    # File naming
    FILENAME_COLUMN = 0  # Column index for request filename
    INVALID_FILENAME_CHARS = r'\/:*?"<>|'
    FILENAME_REPLACEMENT_CHAR = "_"

    # Memory optimization
    ROW_BUFFER_SIZE = 1  # Process rows one at a time

    # Logging verbosity
    VERBOSE = False

    # UUID Generation Configuration
    UUID_FIELDS = []
    UUID_LENGTH = 25

    # Missing Field Handling
    # If True, fields with empty/missing CSV values will be included in JSON with null/empty_string
    INCLUDE_MISSING_FIELDS = True

    @classmethod
    def validate(cls) -> bool:
        """Validate configuration settings."""
        if cls.NULL_MODE not in ["NULL", "EMPTY_STRING"]:
            raise ValueError(f"Invalid NULL_MODE: {cls.NULL_MODE}")

        if cls.OUTPUT_FORMAT not in ["JSON", "TXT"]:
            raise ValueError(f"Invalid OUTPUT_FORMAT: {cls.OUTPUT_FORMAT}")

        if not cls.CSV_FILE.exists():
            raise FileNotFoundError(f"CSV file not found: {cls.CSV_FILE}")

        return True

    @classmethod
    def create_directories(cls) -> None:
        """Create required directories if they don't exist."""
        for directory in [cls.INPUT_DIR, cls.REQUESTS_DIR, cls.LOGS_DIR]:
            directory.mkdir(parents=True, exist_ok=True)
