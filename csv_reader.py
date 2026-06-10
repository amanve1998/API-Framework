"""
Memory-efficient CSV reader using generators and DictReader.
Processes large CSV files one row at a time without buffering.
"""

import csv
from pathlib import Path
from typing import Generator, Dict, List, Optional


class CSVReader:
    """Stream CSV file one row at a time for minimal memory usage."""

    def __init__(self, filepath: Path, encoding: str = "utf-8",
                 delimiter: str = ",", quotechar: str = '"',
                 filename_column: int = 0):
        """
        Initialize CSV reader.

        Args:
            filepath: Path to CSV file
            encoding: File encoding
            delimiter: CSV delimiter
            quotechar: Quote character
            filename_column: Index of column containing request filename
        """
        self.filepath = filepath
        self.encoding = encoding
        self.delimiter = delimiter
        self.quotechar = quotechar
        self.filename_column = filename_column
        self.headers: List[str] = []

    def read_headers(self) -> List[str]:
        """
        Read and return CSV headers.

        The first column is the filename column.
        All subsequent columns are JSON paths.

        Returns:
            List of column headers
        """
        with open(self.filepath, 'r', encoding=self.encoding, newline='') as f:
            reader = csv.reader(f, delimiter=self.delimiter, quotechar=self.quotechar)
            headers = next(reader)

        if not headers:
            raise ValueError("CSV file is empty or has no headers")

        self.headers = headers
        return headers

    def read_data_rows(self) -> Generator[Dict[str, str], None, None]:
        """
        Generate data rows as dictionaries.

        Skips header row. Returns one row at a time for memory efficiency.

        Yields:
            Dictionary mapping column name to value
        """
        with open(self.filepath, 'r', encoding=self.encoding, newline='') as f:
            reader = csv.DictReader(
                f,
                fieldnames=self.headers,
                delimiter=self.delimiter,
                quotechar=self.quotechar
            )
            # Skip header row
            next(reader, None)

            for row in reader:
                yield row

    def get_request_name(self, row: Dict[str, str]) -> str:
        """
        Extract request filename from row.

        Args:
            row: Data row dictionary

        Returns:
            Request name/filename
        """
        filename_header = self.headers[self.filename_column]
        return row.get(filename_header, "unknown")

    def get_json_paths(self) -> List[str]:
        """
        Get JSON path columns (all except first column).

        Returns:
            List of JSON path headers
        """
        return self.headers[1:]

    def row_count(self) -> int:
        """
        Count total rows in CSV (excluding header).

        Returns:
            Number of data rows
        """
        with open(self.filepath, 'r', encoding=self.encoding, newline='') as f:
            return sum(1 for _ in f) - 1  # Subtract header row

    def validate(self) -> bool:
        """
        Validate CSV file structure.

        Checks:
        - File exists
        - File is readable
        - Has at least 2 columns (filename + at least one JSON path)
        - Headers are present

        Returns:
            True if valid

        Raises:
            ValueError: If validation fails
        """
        if not self.filepath.exists():
            raise ValueError(f"CSV file not found: {self.filepath}")

        if not self.filepath.is_file():
            raise ValueError(f"Path is not a file: {self.filepath}")

        try:
            headers = self.read_headers()
            if len(headers) < 2:
                raise ValueError("CSV must have at least 2 columns (filename + at least one JSON path)")
            return True
        except Exception as e:
            raise ValueError(f"Failed to read CSV headers: {e}")


class CSVRowProcessor:
    """Processes individual CSV rows with value extraction and cleanup."""

    @staticmethod
    def extract_row_values(row: Dict[str, str], json_paths: List[str]) -> Dict[str, str]:
        """
        Extract values for JSON paths from row.

        Args:
            row: CSV row dictionary
            json_paths: List of JSON path column headers

        Returns:
            Dictionary mapping JSON path to value
        """
        values = {}
        for path in json_paths:
            if path in row:
                values[path] = row[path]
        return values

    @staticmethod
    def trim_row_values(values: Dict[str, str]) -> Dict[str, str]:
        """
        Trim whitespace from values.

        Args:
            values: Dictionary of path -> value

        Returns:
            Dictionary with trimmed values
        """
        trimmed = {}
        for path, value in values.items():
            if isinstance(value, str):
                trimmed[path] = value.strip()
            else:
                trimmed[path] = value
        return trimmed
