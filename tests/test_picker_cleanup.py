"""Verify terminal settings survive selection and cleanup errors."""
import os, pty, termios, unittest
from unittest import mock
from ytwatch import ui

class PickerCleanup(unittest.TestCase):
    def test_terminal_restored(self):
        for key, stop_fails in [('ENTER',False),('q',False),('ENTER',True)]:
            with self.subTest(key=key, stop_fails=stop_fails):
                master, slave = pty.openpty()
                with os.fdopen(slave) as tty:
                    initial = termios.tcgetattr(tty.fileno())
                    try:
                        live = mock.Mock()
                        if stop_fails: live.stop.side_effect = RuntimeError('simulated live.stop error')
                        with mock.patch.object(ui.sys,'stdin',tty), mock.patch.object(ui,'Live',return_value=live), mock.patch.object(ui,'Console'), mock.patch.object(ui,'_render'), mock.patch.object(ui,'_read_key',return_value=key):
                            items = [ui.PickItem('A'),ui.PickItem('B')]
                            if stop_fails:
                                with self.assertRaises(RuntimeError): ui.choose('Pick',items)
                            elif key == 'q':
                                with self.assertRaises(ui.SelectionCancelled): ui.choose('Pick',items)
                            else:
                                self.assertEqual(ui.choose('Pick',items),[items[0]])
                        self.assertEqual(termios.tcgetattr(tty.fileno()),initial)
                    finally:
                        termios.tcsetattr(tty.fileno(),termios.TCSANOW,initial)
                        os.close(master)
