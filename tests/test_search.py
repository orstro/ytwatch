"""Tests for ytwatch.search."""

import unittest
from unittest import mock

from ytwatch.search import search


def _fake_entries(*rows):
    entries = []
    for row in rows:
        if row is None:
            entries.append(None)
            continue
        entry = {}
        entry.update(row)
        entries.append(entry)
    return {"entries": entries}


class FakeYDL:
    instances: list = []

    def __init__(self, opts=None):
        self.opts = opts or {}
        FakeYDL.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def extract_info(self, url, download=False):
        self.last_url = url
        return _fake_entries(
            {
                "id": "aaa",
                "title": "First",
                "webpage_url": "https://youtube.com/watch?v=aaa",
                "duration": 65,
                "channel": "Chan A",
                "view_count": 1200,
            },
            {
                "id": "bbb",
                "title": "Second",
                "webpage_url": "https://youtube.com/watch?v=bbb",
                "duration": None,
                "uploader": "Chan B",
                "view_count": None,
            },
            {"id": "ccc", "title": "Dead link", "url": "/channel/xyz"},  # not an http url
            None,  # garbage entry
        )


class SearchTests(unittest.TestCase):
    def test_search_parses_entries(self):
        with mock.patch("ytwatch.search.yt_dlp.YoutubeDL", FakeYDL) as ydl_cls:
            results = search("some query", limit=4)
        self.assertEqual(len(results), 2)

        self.assertEqual(results[0].title, "First")
        self.assertEqual(results[0].url, "https://youtube.com/watch?v=aaa")
        self.assertEqual(results[0].duration, 65)
        self.assertEqual(results[0].channel, "Chan A")
        self.assertEqual(results[0].view_count, 1200)

        self.assertEqual(results[1].channel, "Chan B")  # falls back to uploader
        self.assertIsNone(results[1].duration)
        self.assertEqual(results[1].duration_str, "?:??")

    def test_search_duration_format(self):
        from ytwatch.search import SearchResult

        r = SearchResult("x", "t", "u", duration=3661, channel=None, view_count=None)
        self.assertEqual(r.duration_str, "1:01:01")

    def test_search_sets_flat_extraction(self):
        with mock.patch("ytwatch.search.yt_dlp.YoutubeDL", FakeYDL) as ydl_cls:
            search("q", limit=10)
        opts = FakeYDL.instances[-1].opts
        self.assertEqual(opts["extract_flat"], "in_playlist")
        self.assertEqual(opts["retries"], 0)


if __name__ == "__main__":
    unittest.main()