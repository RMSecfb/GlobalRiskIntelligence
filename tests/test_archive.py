import tempfile
import unittest
from pathlib import Path

from monitor.__main__ import initialize
from monitor.intelligence import import_archive


class ArchiveTest(unittest.TestCase):
    def test_repeat_import_preserves_original_records(self):
        with tempfile.TemporaryDirectory() as directory:
            with initialize(Path(directory) / "risk.duckdb") as database:
                count = import_archive(database)
                self.assertEqual(count, import_archive(database))
                self.assertEqual(count, database.execute("SELECT count(*) FROM risk_articles").fetchone()[0])
                self.assertEqual(10, database.execute("SELECT count(*) FROM risk_topics WHERE status='待驗證'").fetchone()[0])
