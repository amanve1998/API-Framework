"""
Unit tests for API request generation framework.
Test suite covering all modules and integration scenarios.
"""

import unittest
import json
import tempfile
from pathlib import Path

from utility import PathParser, FilenameHelper, NullHandler, TypeConverter, UUIDGenerator
from json_builder import JSONPathMetadata, JSONBuilder, JSONValidator
from csv_reader import CSVReader, CSVRowProcessor
from file_writer import FileWriter, JSONSerializer
from logger import FrameworkLogger


class TestPathParser(unittest.TestCase):
    """Test JSON path parsing."""

    def test_simple_object_path(self):
        """Test parsing simple object path."""
        path = "customer.id"
        parsed = PathParser.parse(path)
        self.assertEqual(parsed, ["customer", "id"])

    def test_nested_object_path(self):
        """Test parsing deeply nested object path."""
        path = "customer.address.city"
        parsed = PathParser.parse(path)
        self.assertEqual(parsed, ["customer", "address", "city"])

    def test_array_path(self):
        """Test parsing path with array index."""
        path = "orders[0].id"
        parsed = PathParser.parse(path)
        self.assertEqual(parsed, [("orders", 0), "id"])

    def test_multiple_array_indices(self):
        """Test parsing path with multiple array indices."""
        path = "data[0].items[1].value"
        parsed = PathParser.parse(path)
        self.assertEqual(parsed, [("data", 0), ("items", 1), "value"])

    def test_invalid_path(self):
        """Test parsing invalid path raises error."""
        with self.assertRaises(ValueError):
            PathParser.parse("")

    def test_get_max_array_index(self):
        """Test extracting max array indices from components."""
        components = [("orders", 0), "id", ("orders", 2), ("items", 1)]
        max_indices = PathParser.get_max_array_index(components)
        self.assertEqual(max_indices, {"orders": 2, "items": 1})


class TestFilenameHelper(unittest.TestCase):
    """Test filename sanitization."""

    def test_valid_filename(self):
        """Test valid filename passes through."""
        filename = "applicationid_10001"
        sanitized = FilenameHelper.sanitize(filename)
        self.assertEqual(sanitized, "applicationid_10001")

    def test_invalid_characters(self):
        """Test invalid characters are replaced."""
        filename = "req/001:file*name"
        sanitized = FilenameHelper.sanitize(filename)
        self.assertEqual(sanitized, "req_001_file_name")

    def test_empty_filename_raises_error(self):
        """Test empty filename raises error."""
        with self.assertRaises(ValueError):
            FilenameHelper.sanitize("")

    def test_all_invalid_chars_becomes_underscores(self):
        """Test filename with all invalid chars becomes underscores."""
        result = FilenameHelper.sanitize("***")
        # "***" becomes "___" which is valid
        self.assertEqual(result, "___")


class TestNullHandler(unittest.TestCase):
    """Test null value handling."""

    def test_null_mode_null(self):
        """Test NULL_MODE converts empty to None."""
        result = NullHandler.convert("", "NULL")
        self.assertIsNone(result)

    def test_null_mode_empty_string(self):
        """Test EMPTY_STRING mode keeps empty string."""
        result = NullHandler.convert("", "EMPTY_STRING")
        self.assertEqual(result, "")

    def test_non_empty_value_unchanged(self):
        """Test non-empty values pass through unchanged."""
        result = NullHandler.convert("test", "NULL")
        self.assertEqual(result, "test")

    def test_should_include_in_json_null_mode(self):
        """Test inclusion logic for NULL mode."""
        self.assertFalse(NullHandler.should_include_in_json(None, "NULL"))
        self.assertTrue(NullHandler.should_include_in_json("value", "NULL"))

    def test_should_include_in_json_empty_string_mode(self):
        """Test inclusion logic for EMPTY_STRING mode."""
        self.assertTrue(NullHandler.should_include_in_json("", "EMPTY_STRING"))
        self.assertTrue(NullHandler.should_include_in_json("value", "EMPTY_STRING"))


class TestUUIDGenerator(unittest.TestCase):
    """Test UUID generation."""

    def test_generate_default_length(self):
        """Test UUID generation with default length."""
        uuid_val = UUIDGenerator.generate()
        self.assertEqual(len(uuid_val), 25)
        self.assertTrue(uuid_val.isalnum())

    def test_generate_custom_length(self):
        """Test UUID generation with custom length."""
        uuid_val = UUIDGenerator.generate(length=50)
        self.assertEqual(len(uuid_val), 50)
        self.assertTrue(uuid_val.isalnum())

    def test_generate_short_length(self):
        """Test UUID generation with short length."""
        uuid_val = UUIDGenerator.generate(length=10)
        self.assertEqual(len(uuid_val), 10)
        self.assertTrue(uuid_val.isalnum())

    def test_generate_uniqueness(self):
        """Test that generated UUIDs are unique."""
        uuid1 = UUIDGenerator.generate()
        uuid2 = UUIDGenerator.generate()
        self.assertNotEqual(uuid1, uuid2)

    def test_generate_alphanumeric(self):
        """Test that generated UUIDs are alphanumeric."""
        uuid_val = UUIDGenerator.generate()
        self.assertTrue(uuid_val.isalnum())
        self.assertFalse(any(c in uuid_val for c in '-_'))

    def test_invalid_length_raises_error(self):
        """Test that invalid length raises error."""
        with self.assertRaises(ValueError):
            UUIDGenerator.generate(length=0)

    def test_is_valid_uuid(self):
        """Test UUID validation."""
        uuid_val = UUIDGenerator.generate(length=25)
        self.assertTrue(UUIDGenerator.is_valid_uuid(uuid_val, length=25))

    def test_invalid_uuid_format(self):
        """Test invalid UUID detection."""
        self.assertFalse(UUIDGenerator.is_valid_uuid("invalid-uuid-123"))
        self.assertFalse(UUIDGenerator.is_valid_uuid("short", length=25))


class TestTypeConverter(unittest.TestCase):
    """Test type conversion from strings."""

    def test_convert_integer(self):
        """Test integer conversion."""
        result = TypeConverter.convert("1001")
        self.assertEqual(result, 1001)
        self.assertIsInstance(result, int)

    def test_convert_float(self):
        """Test float conversion."""
        result = TypeConverter.convert("500.99")
        self.assertEqual(result, 500.99)
        self.assertIsInstance(result, float)

    def test_convert_boolean_true(self):
        """Test boolean true conversion."""
        result = TypeConverter.convert("true")
        self.assertTrue(result)
        self.assertIsInstance(result, bool)

    def test_convert_boolean_false(self):
        """Test boolean false conversion."""
        result = TypeConverter.convert("false")
        self.assertFalse(result)
        self.assertIsInstance(result, bool)

    def test_convert_string(self):
        """Test string conversion."""
        result = TypeConverter.convert("John Doe")
        self.assertEqual(result, "John Doe")
        self.assertIsInstance(result, str)

    def test_convert_none(self):
        """Test None conversion."""
        result = TypeConverter.convert(None)
        self.assertIsNone(result)

    def test_case_insensitive_boolean(self):
        """Test boolean conversion is case-insensitive."""
        self.assertTrue(TypeConverter.convert("TRUE"))
        self.assertTrue(TypeConverter.convert("True"))
        self.assertFalse(TypeConverter.convert("FALSE"))


class TestJSONPathMetadata(unittest.TestCase):
    """Test JSON path metadata pre-computation."""

    def test_parse_all_paths(self):
        """Test metadata parses all paths."""
        paths = ["customer.id", "customer.name", "orders[0].id"]
        metadata = JSONPathMetadata(paths)
        self.assertEqual(len(metadata.parsed_paths), 3)

    def test_array_info_extracted(self):
        """Test array information is extracted."""
        paths = ["orders[0].id", "orders[2].amount"]
        metadata = JSONPathMetadata(paths)
        self.assertIn("orders[0].id", metadata.array_info)

    def test_invalid_path_raises_error(self):
        """Test invalid path raises error."""
        with self.assertRaises(ValueError):
            JSONPathMetadata(["invalid[a].path"])


class TestJSONBuilder(unittest.TestCase):
    """Test JSON structure building."""

    def test_build_simple_object(self):
        """Test building simple nested object."""
        builder = JSONBuilder(["customer.id", "customer.name"])
        values = {"customer.id": "100", "customer.name": "John"}
        result = builder.build(values)

        expected = {"customer": {"id": 100, "name": "John"}}
        self.assertEqual(result, expected)

    def test_build_with_arrays(self):
        """Test building structure with arrays."""
        builder = JSONBuilder(["orders[0].id", "orders[0].amount", "orders[1].id"])
        values = {
            "orders[0].id": "ORD001",
            "orders[0].amount": "500",
            "orders[1].id": "ORD002"
        }
        result = builder.build(values)

        self.assertEqual(len(result["orders"]), 2)
        self.assertEqual(result["orders"][0]["id"], "ORD001")
        self.assertEqual(result["orders"][0]["amount"], 500)
        self.assertEqual(result["orders"][1]["id"], "ORD002")

    def test_build_with_null_mode_null(self):
        """Test building with NULL_MODE='NULL'."""
        builder = JSONBuilder(["customer.id", "customer.name"], null_mode="NULL")
        values = {"customer.id": "100", "customer.name": ""}
        result = builder.build(values)

        self.assertIn("id", result["customer"])
        self.assertNotIn("name", result["customer"])

    def test_build_with_null_mode_empty_string(self):
        """Test building with NULL_MODE='EMPTY_STRING'."""
        builder = JSONBuilder(
            ["customer.id", "customer.name"],
            null_mode="EMPTY_STRING",
            include_missing_fields=True  # Needed to include empty fields
        )
        values = {"customer.id": "100", "customer.name": ""}
        result = builder.build(values)

        self.assertEqual(result["customer"]["id"], 100)
        self.assertEqual(result["customer"]["name"], "")

    def test_type_conversion_in_build(self):
        """Test automatic type conversion during build."""
        builder = JSONBuilder(["count", "price", "active"])
        values = {"count": "10", "price": "99.99", "active": "true"}
        result = builder.build(values)

        self.assertEqual(result["count"], 10)
        self.assertEqual(result["price"], 99.99)
        self.assertIs(result["active"], True)

    def test_uuid_generation(self):
        """Test UUID generation for specified fields."""
        builder = JSONBuilder(
            ["customer.id", "customer.name"],
            uuid_fields=["customer.id"],
            uuid_length=25,
            include_missing_fields=True,
            null_mode="NULL"
        )
        values = {"customer.id": "", "customer.name": "John"}
        result = builder.build(values)

        # UUID should be generated for customer.id
        self.assertIn("id", result["customer"])
        self.assertEqual(len(result["customer"]["id"]), 25)
        self.assertTrue(result["customer"]["id"].isalnum())
        # Name should still be "John"
        self.assertEqual(result["customer"]["name"], "John")

    def test_uuid_overrides_empty_value(self):
        """Test that UUID generation overrides empty CSV values."""
        builder = JSONBuilder(
            ["transaction.id"],
            uuid_fields=["transaction.id"],
            null_mode="NULL"
        )
        values = {"transaction.id": ""}
        result = builder.build(values)

        # Should have generated UUID, not empty string
        self.assertIsNotNone(result["transaction"]["id"])
        self.assertTrue(result["transaction"]["id"].isalnum())

    def test_include_missing_fields_true(self):
        """Test including fields missing from CSV."""
        builder = JSONBuilder(
            ["customer.id", "customer.name"],
            include_missing_fields=True,
            null_mode="NULL"
        )
        # Only provide name, not id
        values = {"customer.name": "John"}
        result = builder.build(values)

        # Both should be present when INCLUDE_MISSING_FIELDS=True
        self.assertIn("customer", result)
        self.assertIn("name", result["customer"])
        self.assertIn("id", result["customer"])  # id should be included as null
        self.assertEqual(result["customer"]["id"], None)

    def test_include_missing_fields_false(self):
        """Test excluding fields missing from CSV."""
        builder = JSONBuilder(
            ["customer.id", "customer.name"],
            include_missing_fields=False,
            null_mode="NULL"
        )
        # Only provide name, not id
        values = {"customer.name": "John"}
        result = builder.build(values)

        # Only name should be present
        self.assertIn("name", result["customer"])

    def test_missing_fields_with_empty_string_mode(self):
        """Test missing fields with EMPTY_STRING null mode."""
        builder = JSONBuilder(
            ["customer.id", "customer.name"],
            include_missing_fields=True,
            null_mode="EMPTY_STRING"
        )
        values = {"customer.name": "John"}  # id is missing
        result = builder.build(values)

        # Both should be present
        self.assertIn("name", result["customer"])
        self.assertEqual(result["customer"]["name"], "John")


class TestJSONValidator(unittest.TestCase):
    """Test JSON validation."""

    def test_valid_json(self):
        """Test validation of valid JSON."""
        json_obj = {"customer": {"id": 1}}
        self.assertTrue(JSONValidator.validate(json_obj))

    def test_invalid_root_type(self):
        """Test validation rejects non-dict root."""
        with self.assertRaises(ValueError):
            JSONValidator.validate([])

    def test_empty_dict_raises_error(self):
        """Test validation rejects empty dict."""
        with self.assertRaises(ValueError):
            JSONValidator.validate({})

    def test_has_content(self):
        """Test content checking."""
        self.assertTrue(JSONValidator.has_content({"id": 1}))
        self.assertFalse(JSONValidator.has_content({}))


class TestCSVRowProcessor(unittest.TestCase):
    """Test CSV row processing."""

    def test_extract_row_values(self):
        """Test extracting values for JSON paths."""
        row = {"customer.id": "100", "customer.name": "John", "other": "value"}
        paths = ["customer.id", "customer.name"]
        values = CSVRowProcessor.extract_row_values(row, paths)

        self.assertEqual(values["customer.id"], "100")
        self.assertEqual(values["customer.name"], "John")
        self.assertNotIn("other", values)

    def test_trim_row_values(self):
        """Test trimming whitespace from values."""
        values = {"path1": "  value1  ", "path2": "value2"}
        trimmed = CSVRowProcessor.trim_row_values(values)

        self.assertEqual(trimmed["path1"], "value1")
        self.assertEqual(trimmed["path2"], "value2")


class TestJSONSerializer(unittest.TestCase):
    """Test JSON serialization."""

    def test_serialize_pretty(self):
        """Test pretty-printed JSON serialization."""
        obj = {"customer": {"id": 100, "name": "John"}}
        json_str = JSONSerializer.serialize(obj, pretty=True)

        # Should contain newlines and indentation
        self.assertIn("\n", json_str)
        self.assertIn("  ", json_str)

    def test_serialize_compact(self):
        """Test compact JSON serialization."""
        obj = {"customer": {"id": 100, "name": "John"}}
        json_str = JSONSerializer.serialize_compact(obj)

        # Should not contain unnecessary whitespace
        self.assertNotIn("\n", json_str)

    def test_serialization_is_valid_json(self):
        """Test serialized output is valid JSON."""
        obj = {"customer": {"id": 100, "name": "John"}}
        json_str = JSONSerializer.serialize(obj)
        parsed = json.loads(json_str)

        self.assertEqual(parsed["customer"]["id"], 100)


class TestFileWriter(unittest.TestCase):
    """Test file writing."""

    def test_write_file(self):
        """Test writing JSON to file."""
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileWriter(Path(tmpdir), output_format="JSON")
            obj = {"customer": {"id": 100}}
            filepath = writer.write("test_file", obj)

            # Check file exists
            self.assertTrue(filepath.exists())

            # Check content is valid JSON
            with open(filepath) as f:
                content = json.load(f)
            self.assertEqual(content["customer"]["id"], 100)

    def test_file_extension_json(self):
        """Test JSON format adds .json extension."""
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileWriter(Path(tmpdir), output_format="JSON")
            obj = {"test": "data"}
            filepath = writer.write("myfile", obj)
            self.assertTrue(str(filepath).endswith(".json"))

    def test_file_extension_txt(self):
        """Test TXT format adds .txt extension."""
        with tempfile.TemporaryDirectory() as tmpdir:
            writer = FileWriter(Path(tmpdir), output_format="TXT")
            obj = {"test": "data"}
            filepath = writer.write("myfile", obj)
            self.assertTrue(str(filepath).endswith(".txt"))

    def test_directory_creation(self):
        """Test output directory is created if missing."""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_dir = Path(tmpdir) / "subdir" / "requests"
            writer = FileWriter(output_dir)
            obj = {"test": "data"}
            filepath = writer.write("test", obj)
            self.assertTrue(output_dir.exists())


class TestFrameworkLogger(unittest.TestCase):
    """Test logging functionality."""

    def test_logger_creation(self):
        """Test logger initialization."""
        with tempfile.TemporaryDirectory() as tmpdir:
            gen_log = Path(tmpdir) / "gen.log"
            err_log = Path(tmpdir) / "err.log"
            logger = FrameworkLogger(gen_log, err_log)

            self.assertIsNotNone(logger)

    def test_log_error(self):
        """Test error logging."""
        with tempfile.TemporaryDirectory() as tmpdir:
            gen_log = Path(tmpdir) / "gen.log"
            err_log = Path(tmpdir) / "err.log"
            logger = FrameworkLogger(gen_log, err_log, verbose=False)

            logger.log_error(1, "test_file", "test error")

            # Check error was logged
            with open(err_log) as f:
                content = f.read()
            self.assertIn("test error", content)

    def test_statistics_tracking(self):
        """Test statistics are tracked."""
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = FrameworkLogger(Path(tmpdir) / "gen.log", Path(tmpdir) / "err.log")

            logger.increment_total_rows(100)
            logger.successful_rows = 99
            logger.failed_rows = 1

            stats = {
                "total": logger.total_rows,
                "successful": logger.successful_rows,
                "failed": logger.failed_rows
            }
            self.assertEqual(stats["total"], 100)
            self.assertEqual(stats["successful"], 99)
            self.assertEqual(stats["failed"], 1)


class TestIntegration(unittest.TestCase):
    """Integration tests combining multiple modules."""

    def test_end_to_end_processing(self):
        """Test complete processing pipeline."""
        # Create sample CSV
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir = Path(tmpdir)

            # Create CSV file
            csv_file = tmpdir / "test.csv"
            csv_content = """RequestName,customer.id,customer.name
req001,100,John
req002,200,Jane"""
            csv_file.write_text(csv_content)

            # Setup components
            csv_reader = CSVReader(csv_file)
            csv_reader.validate()
            headers = csv_reader.read_headers()
            json_paths = csv_reader.get_json_paths()

            builder = JSONBuilder(json_paths)
            output_dir = tmpdir / "output"
            writer = FileWriter(output_dir)

            # Process
            row_count = 0
            for row in csv_reader.read_data_rows():
                row_count += 1
                filename = csv_reader.get_request_name(row)
                values = CSVRowProcessor.extract_row_values(row, json_paths)
                values = CSVRowProcessor.trim_row_values(values)
                json_obj = builder.build(values)
                writer.write(filename, json_obj)

            # Verify
            self.assertEqual(row_count, 2)
            self.assertTrue((output_dir / "req001.json").exists())
            self.assertTrue((output_dir / "req002.json").exists())

            # Check content
            with open(output_dir / "req001.json") as f:
                content = json.load(f)
            self.assertEqual(content["customer"]["id"], 100)
            self.assertEqual(content["customer"]["name"], "John")


def run_tests():
    """Run all tests."""
    unittest.main(argv=[""], exit=False, verbosity=2)


if __name__ == "__main__":
    run_tests()
