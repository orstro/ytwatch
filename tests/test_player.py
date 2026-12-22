"""Tests for ytwatch.player."""

import unittest
from unittest import mock

from ytwatch import player


class _FakeInfo:
    def __init__(self, data):
        self._data = data

    def get(self, key, default=None):
        return self._data.get(key, default)

    def __getitem__(self, key):
        return self._data[key]


class FakeYDL:
    instances: list = []
    required = None

    def __init__(self, opts=None):
        self.opts = opts or {}
        self.info = FakeYDL.required
        FakeYDL.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def extract_info(self, url, download=False):
        return self.info


class ResolveTests(unittest.TestCase):
    def _resolve(self, info, **kw):
        FakeYDL.required = _FakeInfo(info)
        FakeYDL.instances.clear()
        with mock.patch.object(player.yt_dlp, "YoutubeDL", FakeYDL):
            stream = player.resolve_stream("https://example.com/watch?v=x", **kw)
        return stream, FakeYDL.instances[-1]

    def test_combined_format_uses_single_url(self):
        stream, ydl = self._resolve({
            "title": "Clip",
            "vcodec": "avc1",
            "acodec": "mp4a",
            "url": "https://media/combined.mp4",
            "requested_formats": [],
        })
        self.assertFalse(stream.is_split)
        self.assertEqual(stream.video_url, "https://media/combined.mp4")

    def test_split_formats(self):
        stream, _ = self._resolve({
            "title": "Clip",
            "vcodec": None,
            "acodec": None,
            "url": None,
            "requested_formats": [
                {"vcodec": "vp9", "acodec": "none", "url": "https://media/video"},
                {"vcodec": "none", "acodec": "opus", "url": "https://media/audio"},
            ],
        })
        self.assertTrue(stream.is_split)
        self.assertEqual(stream.video_url, "https://media/video")
        self.assertEqual(stream.audio_url, "https://media/audio")

    def test_format_cap_applied(self):
        _, ydl = self._resolve({
            "title": "Clip",
            "vcodec": "avc1",
            "acodec": "mp4a",
            "url": "https://media/combined.mp4",
            "requested_formats": [],
        }, max_height=480)
        self.assertIn("height<=480", ydl.opts["format"])

    def test_no_stream_raises(self):
        with self.assertRaises(RuntimeError):
            self._resolve({
                "title": "Clip",
                "vcodec": "none",
                "acodec": "none",
                "url": None,
                "requested_formats": [],
            })


class PlayerCommandTests(unittest.TestCase):
    def test_prefers_mpv(self):
        with mock.patch.object(player.shutil, "which", side_effect=lambda name: f"/usr/bin/{name}" if name == "mpv" else None):
            cmd = player._player_cmd(False)
        self.assertEqual(cmd[0], "/usr/bin/mpv")
        self.assertIn("--force-window=yes", cmd)

    def test_ffplay_fallback(self):
        def which(name):
            return "/usr/bin/ffplay" if name == "ffplay" else None

        with mock.patch.object(player.shutil, "which", side_effect=which):
            cmd = player._player_cmd(False)
        self.assertIn("-nodisp", player._player_cmd(True))

    def test_custom_player_gets_mpv_style_flags(self):
        with mock.patch.object(player.shutil, "which", return_value=None):
            cmd = player._player_cmd(True, player="/opt/other/player")
        self.assertEqual(cmd[0], "/opt/other/player")
        self.assertIn("--no-video", cmd)

    def test_not_found_raises(self):
        with mock.patch.object(player.shutil, "which", return_value=None):
            with self.assertRaises(player.NoPlayerFound):
                player._player_cmd(False)


class PlayTests(unittest.TestCase):
    def test_single_stream_calls_player_directly(self):
        stream = player.Stream("T", "https://media/f.mkv")
        with mock.patch.object(player.shutil, "which", return_value="/usr/bin/mpv"), \
             mock.patch.object(player.subprocess, "call", return_value=7) as call, \
             mock.patch("sys.stdout"):
            rc = player.play(stream)
        self.assertEqual(rc, 7)
        call.assert_called_once_with(["/usr/bin/mpv", "--force-window=yes", stream.video_url])

    def test_ffplay_direct_stream_has_only_one_input(self):
        stream = player.Stream("T", "https://media/f.mkv")
        with mock.patch.object(player.subprocess, "call", return_value=0) as call, mock.patch("sys.stdout"):
            player.play(stream, player="/usr/bin/ffplay")
        call.assert_called_once_with(["/usr/bin/ffplay", "-autoexit", stream.video_url])

    def test_split_stream_without_ffmpeg_raises(self):
        stream = player.Stream("T", "https://media/v", "https://media/a")
        with mock.patch.object(player.shutil, "which", side_effect=lambda n: "/usr/bin/ffplay" if n == "ffplay" else None), \
             mock.patch.object(player.subprocess, "Popen"):
            with self.assertRaises(player.NoFfmpeg):
                player.play(stream)

    def test_split_stream_pipes_through_ffmpeg(self):
        stream = player.Stream("T", "https://media/v", "https://media/a")
        player_proc = mock.Mock()
        player_proc.stdin = mock.Mock()
        player_proc.wait.return_value = 3
        ff_proc = mock.Mock()
        with mock.patch.object(player.shutil, "which", side_effect=lambda n: "/usr/bin/mpv" if n == "mpv" else "/usr/bin/ffmpeg"), \
             mock.patch.object(player.subprocess, "Popen", side_effect=[player_proc, ff_proc]) as popen, \
             mock.patch("sys.stdout"):
            rc = player.play(stream)
        self.assertEqual(rc, 3)
        ff_cmd = popen.call_args_list[1].args[0]
        self.assertEqual(ff_cmd[0], "/usr/bin/ffmpeg")
        self.assertIn("-nostdin", ff_cmd)
        self.assertEqual(popen.call_args_list[1].kwargs["stdin"], player.subprocess.DEVNULL)
        self.assertEqual(popen.call_args_list[0].args[0], ["/usr/bin/mpv", "--force-window=yes", "-"])
        self.assertEqual(popen.call_args_list[0].kwargs["stdin"], player.subprocess.PIPE)
        self.assertIn(stream.video_url, ff_cmd)
        self.assertIn(stream.audio_url, ff_cmd)


if __name__ == "__main__":
    unittest.main()