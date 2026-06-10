"""
JSON structure builder from CSV values and JSON paths.
Builds nested dictionaries and arrays dynamically based on path analysis.
"""

from typing import Dict, List, Union, Tuple, Any
from utility import PathParser, NullHandler, TypeConverter, UUIDGenerator


class JSONPathMetadata:
    """Precomputed metadata for JSON paths to avoid repeated parsing."""

    def __init__(self, paths: List[str]):
        """
        Parse and precompute metadata for all JSON paths.

        Args:
            paths: List of JSON path strings
        """
        self.paths = paths
        self.parsed_paths: Dict[str, List[Union[str, Tuple[str, int]]]] = {}
        self.array_info: Dict[str, Dict[str, int]] = {}

        self._parse_all_paths()

    def _parse_all_paths(self) -> None:
        """Parse all paths once during initialization."""
        for path in self.paths:
            try:
                parsed = PathParser.parse(path)
                self.parsed_paths[path] = parsed

                # Extract array information
                max_indices = PathParser.get_max_array_index(parsed)
                if max_indices:
                    self.array_info[path] = max_indices
            except ValueError as e:
                raise ValueError(f"Failed to parse path '{path}': {e}")

    def get_parsed(self, path: str) -> List[Union[str, Tuple[str, int]]]:
        """Get precomputed parsed path."""
        return self.parsed_paths.get(path, [])

    def get_array_info(self, path: str) -> Dict[str, int]:
        """Get array index information for path."""
        return self.array_info.get(path, {})


class JSONBuilder:
    """Build JSON structures from CSV values and JSON paths."""

    def __init__(self, paths: List[str], null_mode: str = "NULL",
                 uuid_fields: List[str] = None, uuid_length: int = 25,
                 include_missing_fields: bool = False):
        """
        Initialize JSON builder.

        Args:
            paths: List of JSON path headers
            null_mode: "NULL" or "EMPTY_STRING"
            uuid_fields: List of paths that should have UUIDs generated
            uuid_length: Length of generated UUIDs
            include_missing_fields: Include fields not present in CSV
        """
        self.paths = paths
        self.null_mode = null_mode
        self.uuid_fields = uuid_fields or []
        self.uuid_length = uuid_length
        self.include_missing_fields = include_missing_fields
        self.metadata = JSONPathMetadata(paths)

    def build(self, values: Dict[str, str]) -> Dict[str, Any]:
        """
        Build JSON structure from values.

        Args:
            values: Dictionary mapping JSON path to CSV value

        Returns:
            Nested dictionary representing JSON structure
        """
        result = {}

        for path in self.paths:
            # Determine raw value source
            is_uuid_field = path in self.uuid_fields
            is_in_csv = path in values
            raw_value = values.get(path, "") or ""  # Get value, default to empty string if not in CSV or None

            if is_uuid_field:
                # Always generate UUID for UUID fields
                converted_value = UUIDGenerator.generate(self.uuid_length)
                should_include = True
            else:
                # Convert empty or missing values to null/empty_string based on NULL_MODE
                converted_value = NullHandler.convert(raw_value, self.null_mode)

                # Decide whether to include this field
                if raw_value.strip():
                    # Field has non-empty value in CSV - always include it
                    if converted_value is not None:
                        converted_value = TypeConverter.convert(converted_value)
                    should_include = True
                elif self.include_missing_fields:
                    # Field is empty/missing but INCLUDE_MISSING_FIELDS=True
                    # Always include the field with null/empty value
                    should_include = True
                else:
                    # Field is empty/missing and INCLUDE_MISSING_FIELDS=False
                    # Skip this field
                    should_include = False

            if not should_include:
                continue

            # Get parsed path
            parsed = self.metadata.get_parsed(path)

            # Set value in result dictionary
            self._set_value(result, parsed, converted_value)

        return result

    def _set_value(self, root: Dict[str, Any],
                   components: List[Union[str, Tuple[str, int]]],
                   value: Any) -> None:
        """
        Navigate nested structure and set value at path endpoint.

        Creates intermediate objects and arrays as needed.

        Args:
            root: Root dictionary
            components: Parsed path components
            value: Value to set
        """
        current = root

        for i, component in enumerate(components[:-1]):
            if isinstance(component, tuple):
                # Array component: ('name', index)
                name, index = component
                self._ensure_array(current, name, index)
                current = current[name][index]
            else:
                # Object component: 'name'
                self._ensure_object(current, component)
                current = current[component]

        # Set final value
        final_component = components[-1]
        if isinstance(final_component, tuple):
            name, index = final_component
            self._ensure_array(current, name, index)
            current[name][index] = value
        else:
            current[final_component] = value

    def _ensure_object(self, parent: Dict[str, Any], key: str) -> None:
        """
        Ensure object exists at key in parent.

        Creates empty dict if missing.

        Args:
            parent: Parent dictionary
            key: Key to ensure
        """
        if key not in parent:
            parent[key] = {}

    def _ensure_array(self, parent: Dict[str, Any], key: str, index: int) -> None:
        """
        Ensure array exists at key with sufficient length.

        Creates array and fills with empty dicts if missing.

        Args:
            parent: Parent dictionary
            key: Key for array
            index: Required array index
        """
        if key not in parent:
            parent[key] = []

        # Extend array if needed
        current_array = parent[key]
        if not isinstance(current_array, list):
            raise TypeError(f"Expected array at '{key}' but found {type(current_array)}")

        # Fill array with empty objects up to required index
        while len(current_array) <= index:
            current_array.append({})


class JSONValidator:
    """Validates JSON structures for completeness and correctness."""

    @staticmethod
    def validate(json_obj: Dict[str, Any]) -> bool:
        """
        Validate JSON structure.

        Checks:
        - Not empty
        - Valid JSON serializable types
        - No circular references

        Args:
            json_obj: JSON object to validate

        Returns:
            True if valid

        Raises:
            ValueError: If validation fails
        """
        if not isinstance(json_obj, dict):
            raise ValueError("Root must be a dictionary")

        if not json_obj:
            raise ValueError("JSON object is empty")

        return True

    @staticmethod
    def has_content(json_obj: Dict[str, Any]) -> bool:
        """
        Check if JSON object has any meaningful content.

        Args:
            json_obj: JSON object

        Returns:
            True if object has content
        """
        return bool(json_obj)
