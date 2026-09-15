"""Tests for ytwatch.history."""

import os
import shutil
import tempfile
import unittest

from ytwatch import history


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.mkdtemp()
        self._old = os.environ.get("XDG_DATA_HOME")
        os.environ["XDG_DATA_HOME"] = self._tmp

    def tearDown(self):
        if self._old is None:
            os.environ.pop("XDG_DATA_HOME", None)
        else:
            os.environ["XDG_DATA_HOME"] = self._old
        shutil.rmtree(self._tmp, ignore_errors=True)

    def test_record_and_list(self):
        history.record("u1", "First", duration=65, channel="Chan")
        history.record("u2", "Second")
        entries = history.entries()
        self.assertEqual([e.title for e in entries], ["Second", "First"])
        self.assertEqual(entries[1].duration, 65)
        self.assertEqual(entries[1].channel, "Chan")

    def test_duplicate_moves_to_front(self):
        history.record("u1", "First")
        history.record("u2", "Second")
        history.record("u1", "First again")
        entries = history.entries()
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0].url, "u1")
        self.assertEqual(entries[0].title, "First again")

    def test_clear(self):
        history.record("u1", "First")
        history.clear()
        self.assertEqual(history.entries(), [])

    def test_empty_url_ignored(self):
        history.record("", "nope")
        self.assertEqual(history.entries(), [])

    def test_missing_file_ok(self):
        self.assertEqual(history.entries(), [])


if __name__ == "__main__":
    unittest.main()