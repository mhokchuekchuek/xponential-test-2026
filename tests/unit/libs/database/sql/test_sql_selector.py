"""Tests for SQL selector, base abstraction, and SQLite client."""

import os
import sys
import tempfile
import types
import unittest

from src.libs.database.sql.base import BaseSQLDatabase
from src.libs.database.sql.selector import SQLSelector
from src.libs.database.sql.sqlite.main import SQLiteClient


class TestSQLSelector(unittest.TestCase):
    def setUp(self) -> None:
        self.module_name = "src.libs.database.sql.sqlite.main"
        module = types.ModuleType(self.module_name)

        class SQLiteClient(BaseSQLDatabase):
            def __init__(self, **kwargs):
                self.kwargs = kwargs

            def execute(self, query, params=()):
                return 0

            def query(self, query, params=()):
                return []

            def get_tables(self):
                return []

            def get_schema(self, table_name):
                return []

            def get_db_type(self):
                return "sqlite"

        module.SQLiteClient = SQLiteClient
        sys.modules[self.module_name] = module

    def tearDown(self) -> None:
        sys.modules.pop(self.module_name, None)

    def test_create_sqlite_provider(self) -> None:
        client = SQLSelector.create("sqlite", db_path="/tmp/test.db")
        self.assertEqual(client.kwargs["db_path"], "/tmp/test.db")

    def test_unknown_provider_fails(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unknown provider 'missing'"):
            SQLSelector.create("missing")

    def test_list_providers(self) -> None:
        self.assertEqual(SQLSelector.list_providers(), ["sqlite"])


class TestBaseSQLDatabase(unittest.TestCase):
    def test_cannot_instantiate_abc(self) -> None:
        with self.assertRaises(TypeError):
            BaseSQLDatabase()


class TestSQLiteClient(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmp_dir, "test.db")
        self.client = SQLiteClient(db_path=self.db_path)

    def tearDown(self) -> None:
        self.client.close()

    def test_get_db_type(self) -> None:
        self.assertEqual(self.client.get_db_type(), "sqlite")

    def test_execute_and_query(self) -> None:
        self.client.execute(
            "CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)"
        )
        self.client.execute("INSERT INTO items (name) VALUES (?)", ("apple",))
        results = self.client.query("SELECT * FROM items")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "apple")

    def test_get_tables(self) -> None:
        self.client.execute("CREATE TABLE test_table (id INTEGER PRIMARY KEY)")
        tables = self.client.get_tables()
        self.assertIn("test_table", tables)

    def test_context_manager(self) -> None:
        with SQLiteClient(db_path=self.db_path) as client:
            self.assertEqual(client.get_db_type(), "sqlite")
