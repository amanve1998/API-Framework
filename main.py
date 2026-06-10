"""
Main orchestration for API request generation framework.
Coordinates CSV reading, JSON building, and file writing.
"""

import sys
from pathlib import Path

from config import Config
from csv_reader import CSVReader, CSVRowProcessor
from json_builder import JSONBuilder, JSONValidator
from file_writer import FileWriter
from logger import FrameworkLogger


class APIRequestGenerator:
    """Main framework for generating API requests from CSV."""

    def __init__(self, config: type = Config):
        """
        Initialize generator.

        Args:
            config: Configuration class
        """
        self.config = config
        self.logger: FrameworkLogger = None
        self.csv_reader: CSVReader = None
        self.json_builder: JSONBuilder = None
        self.file_writer: FileWriter = None

    def initialize(self) -> bool:
        """
        Initialize all components.

        Returns:
            True if initialization successful

        Raises:
            Exception: If initialization fails
        """
        try:
            # Validate configuration
            self.config.validate()

            # Create directories
            self.config.create_directories()

            # Initialize logger
            self.logger = FrameworkLogger(
                self.config.GENERATION_LOG,
                self.config.ERROR_LOG,
                verbose=self.config.VERBOSE
            )

            # Initialize CSV reader
            self.csv_reader = CSVReader(
                filepath=self.config.CSV_FILE,
                encoding=self.config.CSV_ENCODING,
                delimiter=self.config.CSV_DELIMITER,
                quotechar=self.config.CSV_QUOTECHAR,
                filename_column=self.config.FILENAME_COLUMN
            )

            # Validate CSV
            self.csv_reader.validate()

            # Read headers
            headers = self.csv_reader.read_headers()
            json_paths = self.csv_reader.get_json_paths()

            self.logger.log_info(f"CSV Headers: {len(headers)} columns")
            self.logger.log_info(f"JSON Paths: {len(json_paths)} paths")

            # Log UUID configuration
            if self.config.UUID_FIELDS:
                self.logger.log_info(f"UUID Generation Enabled: {len(self.config.UUID_FIELDS)} fields")
                self.logger.log_info(f"UUID Length: {self.config.UUID_LENGTH} characters")

            # Log missing field handling
            if self.config.INCLUDE_MISSING_FIELDS:
                self.logger.log_info("Missing Field Handling: INCLUDE (null/empty_string)")

            # Initialize JSON builder
            self.json_builder = JSONBuilder(
                json_paths,
                null_mode=self.config.NULL_MODE,
                uuid_fields=self.config.UUID_FIELDS,
                uuid_length=self.config.UUID_LENGTH,
                include_missing_fields=self.config.INCLUDE_MISSING_FIELDS
            )

            # Initialize file writer
            self.file_writer = FileWriter(
                self.config.REQUESTS_DIR,
                self.config.OUTPUT_FORMAT
            )

            self.logger.log_info("Framework initialized successfully")
            return True

        except Exception as e:
            if self.logger:
                self.logger.log_warning(f"Initialization failed: {e}")
            raise

    def process(self) -> bool:
        """
        Main processing loop.

        Reads CSV rows, generates JSON, and writes files.

        Returns:
            True if processing completed
        """
        try:
            self.logger.start()

            row_num = 0
            for row in self.csv_reader.read_data_rows():
                row_num += 1
                self.logger.increment_total_rows()

                try:
                    # Get request filename
                    filename = self.csv_reader.get_request_name(row)

                    # Extract JSON path values
                    json_paths = self.csv_reader.get_json_paths()
                    values = CSVRowProcessor.extract_row_values(row, json_paths)
                    values = CSVRowProcessor.trim_row_values(values)

                    # Build JSON structure
                    json_obj = self.json_builder.build(values)

                    # Validate JSON
                    JSONValidator.validate(json_obj)

                    # Write to file
                    self.file_writer.write(filename, json_obj)

                    # Log success
                    self.logger.log_success()

                except Exception as e:
                    # Log error and continue
                    error_msg = str(e)
                    try:
                        self.logger.log_error(row_num, filename, error_msg)
                    except:
                        self.logger.log_error(row_num, "unknown", error_msg)

                # Log progress
                self.logger.log_progress(row_num, self.config.BATCH_LOG_INTERVAL)

                # Check row limit
                if self.config.MAX_ROWS and row_num >= self.config.MAX_ROWS:
                    self.logger.log_info(f"Reached maximum row limit: {self.config.MAX_ROWS}")
                    break

            # Finish logging
            self.logger.finish()
            return True

        except Exception as e:
            self.logger.log_warning(f"Processing failed: {e}")
            self.logger.finish()
            raise


def main():
    """
    Entry point for API request generation.

    Returns:
        Exit code (0 for success, 1 for failure)
    """
    try:
        generator = APIRequestGenerator(Config)
        generator.initialize()
        generator.process()
        print(f"\nGeneration complete! Check {Config.REQUESTS_DIR} for output files.")
        return 0

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
