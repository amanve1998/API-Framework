"""
File output system for generated JSON request files.
Handles JSON serialization, file writing, and directory management.
"""

import json
from pathlib import Path
from typing import Dict, Any
from utility import FilenameHelper


class FileWriter:
    """Writes JSON structures to files."""

    def __init__(self, output_dir: Path, output_format: str = "JSON"):
        """
        Initialize file writer.

        Args:
            output_dir: Directory for output files
            output_format: "JSON" or "TXT"
        """
        self.output_dir = output_dir
        self.output_format = output_format
        self._ensure_output_dir()

    def _ensure_output_dir(self) -> None:
        """Create output directory if it doesn't exist."""
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def write(self, filename: str, json_obj: Dict[str, Any]) -> Path:
        """
        Write JSON object to file.

        Args:
            filename: Base filename (without extension)
            json_obj: JSON object to write

        Returns:
            Path to written file

        Raises:
            ValueError: If filename is invalid
            IOError: If write fails
        """
        # Sanitize filename
        sanitized = FilenameHelper.sanitize(filename)

        # Add extension
        extension = ".json" if self.output_format == "JSON" else ".txt"
        filepath = self.output_dir / f"{sanitized}{extension}"

        # Serialize JSON
        json_str = json.dumps(json_obj, indent=2, ensure_ascii=False)

        # Write to file
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(json_str)
        except IOError as e:
            raise IOError(f"Failed to write file {filepath}: {e}")

        return filepath

    def get_file_path(self, filename: str) -> Path:
        """
        Get the full file path for a given filename.

        Args:
            filename: Base filename

        Returns:
            Full file path
        """
        sanitized = FilenameHelper.sanitize(filename)
        extension = ".json" if self.output_format == "JSON" else ".txt"
        return self.output_dir / f"{sanitized}{extension}"


class JSONSerializer:
    """Custom JSON serialization with handling for special types."""

    @staticmethod
    def serialize(obj: Dict[str, Any], pretty: bool = True) -> str:
        """
        Serialize JSON object to string.

        Args:
            obj: Object to serialize
            pretty: Whether to pretty-print

        Returns:
            JSON string
        """
        indent = 2 if pretty else None
        return json.dumps(obj, indent=indent, ensure_ascii=False, sort_keys=False)

    @staticmethod
    def serialize_compact(obj: Dict[str, Any]) -> str:
        """
        Serialize JSON object to compact string.

        Args:
            obj: Object to serialize

        Returns:
            Compact JSON string
        """
        return json.dumps(obj, separators=(',', ':'), ensure_ascii=False)


class BatchFileWriter:
    """Handles writing multiple files efficiently."""

    def __init__(self, output_dir: Path, output_format: str = "JSON"):
        """
        Initialize batch writer.

        Args:
            output_dir: Directory for output files
            output_format: "JSON" or "TXT"
        """
        self.writer = FileWriter(output_dir, output_format)
        self.written_count = 0
        self.failed_count = 0

    def write(self, filename: str, json_obj: Dict[str, Any]) -> Path:
        """
        Write a single file.

        Args:
            filename: Base filename
            json_obj: JSON object

        Returns:
            Path to written file
        """
        filepath = self.writer.write(filename, json_obj)
        self.written_count += 1
        return filepath

    def get_stats(self) -> Dict[str, int]:
        """
        Get write statistics.

        Returns:
            Dictionary with written_count and failed_count
        """
        return {
            "written": self.written_count,
            "failed": self.failed_count
        }
