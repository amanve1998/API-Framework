"""
Utility functions for path parsing, filename sanitization, and data handling.
"""

import re
import uuid
import random
import string
from typing import List, Union, Tuple


class PathParser:
    """Parser for JSON path expressions like 'customer.address[0].city'."""

    @staticmethod
    def parse(path: str) -> List[Union[str, Tuple[str, int]]]:
        """
        Parse a JSON path string into components.

        Examples:
            'customer.id' -> ['customer', 'id']
            'orders[0].amount' -> [('orders', 0), 'amount']
            'customer.accounts[1].id' -> ['customer', ('accounts', 1), 'id']

        Args:
            path: JSON path string

        Returns:
            List of path components (strings for objects, tuples for arrays)

        Raises:
            ValueError: If path format is invalid
        """
        if not path or not isinstance(path, str):
            raise ValueError(f"Invalid path: {path}")

        # Validate that brackets only contain digits
        invalid_bracket = re.search(r'\[[^\d\]]*[^\d]+[^\]]*\]', path)
        if invalid_bracket:
            raise ValueError(f"Invalid array notation in path: {path}")

        components = []

        # Find all parts: word characters, with optional [digits]
        # Pattern matches: 'word' or 'word[0]' or 'word[0][1]'
        pattern = r'(\w+(?:\[\d+\])*)'
        matches = re.findall(pattern, path)

        if not matches:
            raise ValueError(f"No components found in path: {path}")

        for match in matches:
            if '[' in match:
                # Handle 'name[0]' or 'name[0][1]'
                base_match = re.match(r'(\w+)((?:\[\d+\])+)', match)
                if not base_match:
                    raise ValueError(f"Invalid array notation in path: {path}")

                name = base_match.group(1)
                indices_str = base_match.group(2)

                # Extract all indices
                indices = re.findall(r'\[(\d+)\]', indices_str)
                if not indices:
                    raise ValueError(f"Invalid array notation in path: {path}")

                # Add first index with name
                components.append((name, int(indices[0])))

                # Add any additional indices as separate components
                for idx in indices[1:]:
                    components.append((name, int(idx)))
            else:
                # Simple object key
                components.append(match)

        if not components:
            raise ValueError(f"No components found in path: {path}")

        return components

    @staticmethod
    def get_max_array_index(components: List[Union[str, Tuple[str, int]]]) -> dict:
        """
        Get the maximum array index for each array in path.

        Args:
            components: Parsed path components

        Returns:
            Dict mapping array names to max indices
        """
        max_indices = {}
        for component in components:
            if isinstance(component, tuple):
                name, index = component
                if name not in max_indices:
                    max_indices[name] = index
                else:
                    max_indices[name] = max(max_indices[name], index)
        return max_indices


class FilenameHelper:
    """Handles filename sanitization and validation."""

    @staticmethod
    def sanitize(filename: str, replacement_char: str = "_") -> str:
        """
        Sanitize filename by removing/replacing invalid characters.

        Invalid characters: \ / : * ? " < > |

        Args:
            filename: Original filename
            replacement_char: Character to replace invalid chars with

        Returns:
            Sanitized filename
        """
        if not filename:
            raise ValueError("Filename cannot be empty")

        # Remove invalid filesystem characters
        invalid_chars = r'[\\/:*?"<>|]'
        sanitized = re.sub(invalid_chars, replacement_char, filename)

        # Remove leading/trailing spaces and dots
        sanitized = sanitized.strip('. ')

        if not sanitized:
            raise ValueError("Filename results in empty string after sanitization")

        return sanitized


class NullHandler:
    """Handles null value conversion based on configuration."""

    @staticmethod
    def convert(value: str, null_mode: str) -> Union[str, None]:
        """
        Convert blank CSV values to null or empty string.

        Args:
            value: CSV cell value
            null_mode: "NULL" or "EMPTY_STRING"

        Returns:
            Converted value (None or empty string)
        """
        if value == "" or value is None:
            if null_mode == "NULL":
                return None
            else:  # EMPTY_STRING
                return ""
        return value

    @staticmethod
    def should_include_in_json(value: Union[str, None], null_mode: str) -> bool:
        """
        Determine if value should be included in JSON output.

        Args:
            value: Converted value
            null_mode: Configuration mode

        Returns:
            True if value should be included
        """
        if null_mode == "NULL":
            return value is not None
        else:  # EMPTY_STRING
            return True


class UUIDGenerator:
    """Generates unique alphanumeric identifiers."""

    @staticmethod
    def generate(length: int = 25) -> str:
        """
        Generate a unique alphanumeric UUID.

        Args:
            length: Length of the UUID (default 25)

        Returns:
            Alphanumeric string of specified length
        """
        if length < 1:
            raise ValueError("UUID length must be at least 1")

        # Use UUID for randomness, then convert to alphanumeric
        random_string = uuid.uuid4().hex[:10]  # Get 10 hex characters
        remaining_length = length - len(random_string)

        # Generate remaining characters from alphanumeric set
        charset = string.ascii_uppercase + string.digits
        additional = ''.join(random.choices(charset, k=max(0, remaining_length)))

        result = random_string + additional
        return result[:length]  # Ensure exact length

    @staticmethod
    def is_valid_uuid(value: str, length: int = 25) -> bool:
        """
        Check if value is a valid alphanumeric UUID.

        Args:
            value: Value to check
            length: Expected length

        Returns:
            True if valid UUID format
        """
        if not isinstance(value, str):
            return False
        return len(value) == length and value.isalnum()


class TypeConverter:
    """Converts CSV string values to appropriate JSON types."""

    @staticmethod
    def convert(value: str) -> Union[str, int, float, bool, None]:
        """
        Attempt to convert string value to appropriate type.

        Conversion order:
        1. None/Null
        2. Boolean (true/false, case-insensitive)
        3. Integer
        4. Float
        5. String

        Args:
            value: String value from CSV

        Returns:
            Converted value
        """
        if value is None:
            return None

        if isinstance(value, str):
            value_lower = value.strip().lower()

            # Check for boolean
            if value_lower == "true":
                return True
            if value_lower == "false":
                return False

            # Check for integer
            try:
                if '.' not in value:
                    return int(value)
            except ValueError:
                pass

            # Check for float
            try:
                return float(value)
            except ValueError:
                pass

        # Return as string
        return value
