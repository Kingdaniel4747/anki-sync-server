import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from backup_retention import prune_backups


class BackupRetentionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)

    def archive(self, day, age, prefix="anki_backup"):
        path = self.directory / f"{prefix}_202611{day:02}_120000.tar.gz"
        path.write_bytes(b"backup")
        modified = time.time() - age * 86400
        os.utime(path, (modified, modified))
        return path

    def test_count_keeps_newest_by_modification_time(self):
        oldest = self.archive(17, 3)
        newest = self.archive(15, 0)
        middle = self.archive(16, 1, "pre_restore")
        self.assertEqual(prune_backups(self.directory, 7, 2), 1)
        self.assertFalse(oldest.exists())
        self.assertTrue(newest.exists())
        self.assertTrue(middle.exists())

    def test_unlimited_still_removes_expired_archives(self):
        expired = self.archive(10, 8)
        recent = [self.archive(day, 1) for day in (15, 16, 17)]
        self.assertEqual(prune_backups(self.directory, 7, 0), 1)
        self.assertFalse(expired.exists())
        self.assertTrue(all(path.exists() for path in recent))

    def test_age_and_count_apply_together(self):
        expired = self.archive(10, 8)
        excess = self.archive(15, 2)
        newest = self.archive(17, 0)
        self.assertEqual(prune_backups(self.directory, 7, 1), 2)
        self.assertFalse(expired.exists())
        self.assertFalse(excess.exists())
        self.assertTrue(newest.exists())

    def test_unrelated_files_and_directories_are_untouched(self):
        unrelated = self.directory / "notes.tar.gz"
        unrelated.touch()
        staging = self.directory / ".archive.staging"
        staging.touch()
        folder = self.directory / "anki_backup_20261101_120000.tar.gz"
        folder.mkdir()
        self.archive(17, 0)
        self.assertEqual(prune_backups(self.directory, 7, 1), 0)
        self.assertTrue(unrelated.exists())
        self.assertTrue(staging.exists())
        self.assertTrue(folder.is_dir())

    def test_invalid_settings_do_not_delete_anything(self):
        archive = self.archive(10, 10)
        for days, maximum in ((0, 1), (7, -1), (7, 36501)):
            with self.assertRaises(ValueError):
                prune_backups(self.directory, days, maximum)
        self.assertTrue(archive.exists())


if __name__ == "__main__":
    unittest.main()
