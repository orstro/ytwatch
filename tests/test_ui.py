"""Tests for ytwatch.ui picking/navigation helpers."""

import io
import unittest
from contextlib import redirect_stdout
from unittest import mock

from ytwatch.ui import PickItem, SelectionCancelled, _parse_choice, _split_subtitle, choose


def _items(n=3):
    return [PickItem(label=f"Video {i}", subtitle=f"{i}:00  ·  Chan", detail=f"{i}k views", data=i) for i in range(n)]


class ParseChoiceTests(unittest.TestCase):
    def test_single(self):
        self.assertEqual(_parse_choice("3", 5), (2,))

    def test_multi_commas(self):
        self.assertEqual(_parse_choice("1,4,7", 7), (0, 3, 6))

    def test_ranges(self):
        self.assertEqual(_parse_choice("1-3", 5), (0, 1, 2))

    def test_out_of_range_rejected(self):
        self.assertIsNone(_parse_choice("0", 3))
        self.assertIsNone(_parse_choice("9", 3))

    def test_garbage_rejected(self):
        self.assertIsNone(_parse_choice("abc", 3))
        self.assertIsNone(_parse_choice("", 3))

    def test_empty_token_ok(self):
        self.assertEqual(_parse_choice("2,", 3), (1,))

    def test_duplicates_deduped(self):
        self.assertEqual(_parse_choice("1,1,2", 3), (0, 1))

    def test_mixed_range_and_single(self):
        self.assertEqual(_parse_choice("2-3,5", 6), (1, 2, 4))


class SplitSubtitleTests(unittest.TestCase):
    def test_splits(self):
        self.assertEqual(_split_subtitle("3:33  ·  Rick Astley"), ("3:33", "Rick Astley"))

    def test_no_separator(self):
        self.assertEqual(_split_subtitle("just a label"), ("just a label", ""))

    def test_none(self):
        self.assertEqual(_split_subtitle(None), ("", ""))


class ChooseTests(unittest.TestCase):
    def test_single_item_shortcircuits(self):
        out = choose("t", [PickItem(label="only")])
        self.assertEqual([i.label for i in out], ["only"])

    def test_no_items_raises(self):
        with self.assertRaises(SelectionCancelled):
            choose("t", [])

    def test_non_tty_single_select(self):
        with mock.patch("ytwatch.ui.sys.stdin.isatty", return_value=False), \
             mock.patch("builtins.input", side_effect=["2"]), \
             redirect_stdout(io.StringIO()):
            picked = choose("title", _items(), allow_multi=False)
        self.assertEqual(picked, [_items()[1]])

    def test_non_tty_multi_select(self):
        with mock.patch("ytwatch.ui.sys.stdin.isatty", return_value=False), \
             mock.patch("builtins.input", side_effect=["1,3"]), \
             redirect_stdout(io.StringIO()):
            picked = choose("title", _items(), allow_multi=True)
        self.assertEqual([p.data for p in picked], [0, 2])

    def test_non_tty_invalid_then_valid(self):
        with mock.patch("ytwatch.ui.sys.stdin.isatty", return_value=False), \
             mock.patch("builtins.input", side_effect=["99", "2"]), \
             redirect_stdout(io.StringIO()):
            picked = choose("title", _items())
        self.assertEqual(picked[0].data, 1)


if __name__ == "__main__":
    unittest.main()