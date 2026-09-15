"""Tests for ytwatch.config and ytwatch.cli helpers."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ytwatch import cli, config


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self._tmp = Path(tempfile.mkdtemp()) / "config.json"

    def tearDown(self):
        try:
            self._tmp.unlink(missing_ok=True)
        except OSError:
            pass

    def test_defaults(self):
        with mock.patch.object(config, "CONFIG_FILE", self._tmp):
            cfg = config.load()
        self.assertEqual(cfg.get("quality"), 1080)
        self.assertIsNone(cfg.get("player"))
        self.assertFalse(cfg.get("audio_only"))

    def test_loads_file_and_overrides(self):
        self._tmp.write_text(json.dumps({"quality": 480, "player": "mpv"}))
        with mock.patch.object(config, "CONFIG_FILE", self._tmp):
            cfg = config.load()
        self.assertEqual(cfg.get("quality"), 480)
        self.assertEqual(cfg.get("player"), "mpv")
        self.assertEqual(cfg.get("results"), 10)  # untouched default

    def test_save_user_config_merges(self):
        self._tmp.write_text(json.dumps({"quality": 480}))
        with mock.patch.object(config, "CONFIG_FILE", self._tmp):
            config.save_user_config({"audio_only": True})
            cfg = config.load()
        self.assertEqual(cfg.get("quality"), 480)
        self.assertTrue(cfg.get("audio_only"))

    def test_bad_file_falls_back_to_defaults(self):
        self._tmp.write_text("{not json")
        with mock.patch.object(config, "CONFIG_FILE", self._tmp):
            cfg = config.load()
        self.assertEqual(cfg.get("quality"), 1080)


class CliHelperTests(unittest.TestCase):
    def test_looks_like_url(self):
        self.assertTrue(cli._looks_like_url("https://youtube.com/watch?v=abc"))
        self.assertTrue(cli._looks_like_url("http://x.co/a"))
        self.assertFalse(cli._looks_like_url("never gonna give"))
        self.assertFalse(cli._looks_like_url("https://a b"))

    def test_fmt_views(self):
        self.assertEqual(cli._fmt_views(1200), "1K views")
        self.assertEqual(cli._fmt_views(1_500_000), "1.5M views")
        self.assertEqual(cli._fmt_views(42), "42 views")
        self.assertEqual(cli._fmt_views(None), "")

    def test_fmt_duration(self):
        self.assertEqual(cli._fmt_duration(65), "1:05")
        self.assertEqual(cli._fmt_duration(3665), "1:01:05")

    def test_coerce(self):
        self.assertTrue(cli._coerce("true"))
        self.assertFalse(cli._coerce("FALSE"))
        self.assertIsNone(cli._coerce("none"))
        self.assertEqual(cli._coerce("720"), 720)
        self.assertEqual(cli._coerce("mpv"), "mpv")

    def test_config_pairs(self):
        self.assertEqual(cli._config_pairs([]), [])
        self.assertEqual(cli._config_pairs(["quality=720"]), [("quality", "720")])
        self.assertEqual(cli._config_pairs(["quality", "720", "player", "mpv"]), [("quality", "720"), ("player", "mpv")])
        self.assertEqual(cli._config_pairs(["quality=480", "player", "ffplay"]), [("quality", "480"), ("player", "ffplay")])
        self.assertIsNone(cli._config_pairs(["quality"]))

    def test_sources_direct_url(self):
        self.assertEqual(cli._sources(["https://youtube.com/watch?v=x"], 10, allow_multi=False), [("https://youtube.com/watch?v=x", None, None)])


class CliMainTests(unittest.TestCase):
    def test_unknown_command_fails(self):
        with self.assertRaises(SystemExit) as ctx:
            cli.build_parser().parse_args(["nope"])
        self.assertNotEqual(ctx.exception.code, 0)

    def test_missing_required_subcommand_fails(self):
        with self.assertRaises(SystemExit):
            cli.build_parser().parse_args([])

    def test_config_show_roundtrip(self):
        tmp = Path(tempfile.mkdtemp()) / "config.json"
        with mock.patch.object(config, "CONFIG_FILE", tmp), \
             mock.patch.object(cli, "_config", config), \
             mock.patch("sys.stdout"):
            rc = cli.main(["config"])
        self.assertEqual(rc, 0)


class DownloadModuleTests(unittest.TestCase):
    def test_audio_only_opts(self):
        from ytwatch import download

        captured = {}

        class FakeYDL:
            def __init__(self, opts):
                captured["opts"] = opts

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return False

            def download(self, urls):
                captured["urls"] = urls
                return 0

        with mock.patch.object(download.yt_dlp, "YoutubeDL", FakeYDL), \
             mock.patch("sys.stdout"):
            rc = download.download("https://e/u", Path("/tmp/dl"), audio_only=True)

        self.assertEqual(rc, 0)
        self.assertEqual(captured["urls"], ["https://e/u"])
        self.assertIn("FFmpegExtractAudio", str(captured["opts"].get("postprocessors")))
        self.assertIn("preferredcodec", str(captured["opts"].get("postprocessors")))
        self.assertIn("/tmp/dl", str(captured["opts"]["outtmpl"]))


if __name__ == "__main__":
    unittest.main()