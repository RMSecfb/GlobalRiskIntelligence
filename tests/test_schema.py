import tempfile
import unittest
from pathlib import Path

from monitor.__main__ import initialize


class SchemaTest(unittest.TestCase):
    def test_initialize_is_repeatable(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "risk.duckdb"
            initialize(path).close()
            with initialize(path) as database:
                self.assertEqual(len(database.execute("SHOW TABLES").fetchall()), 17)
