import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import main  # noqa: E402
from webview.util import parse_file_type  # noqa: E402


class FakeWindow:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = []

    def create_file_dialog(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        if self.error:
            raise self.error
        return self.result


class InputValidationTests(unittest.TestCase):
    def test_serial_accepts_normal_and_rejects_injection(self):
        self.assertEqual(main._clean_serial(" ABC123 "), "ABC123")
        self.assertIsNone(main._clean_serial("abc; rm -rf"))
        self.assertIsNone(main._clean_serial(""))
        self.assertIsNone(main._clean_serial(None))

    def test_path_error(self):
        self.assertIsNone(main._path_error("C:\\roms\\boot.img"))
        self.assertIsNotNone(main._path_error("bad\x00path"))
        self.assertIsNotNone(main._path_error("", required=True))

    def test_bounded_int_rejects_bool_and_out_of_range(self):
        self.assertEqual(main._bounded_int("5", 1, 10), 5)
        self.assertIsNone(main._bounded_int(True, 0, 10))
        self.assertIsNone(main._bounded_int(11, 0, 10))

    def test_animation_scale_limits(self):
        self.assertIsNone(main._optimizer_value_error("set_animation", 1.0))
        self.assertIsNotNone(main._optimizer_value_error("set_animation", 11))
        self.assertIsNotNone(main._optimizer_value_error("set_animation", float("nan")))


class FileDialogTests(unittest.TestCase):
    def test_every_file_filter_is_valid_for_pywebview(self):
        api = main.Api()
        api.set_window(FakeWindow(result=None))
        for kind in ("img", "zip", "tgz", "boot_source", "rom_package",
                     "payload", "apk", "loader", "auth", "all"):
            filters = self._filters_for(api, kind)
            for f in filters:
                parse_file_type(f)

    def test_open_file_dialog_returns_selected_path(self):
        api = main.Api()
        api.set_window(FakeWindow(result=("C:\\roms\\boot.img",)))
        self.assertEqual(api.open_file_dialog("boot_source"), "C:\\roms\\boot.img")

    def test_open_file_dialog_cancel_returns_none(self):
        api = main.Api()
        api.set_window(FakeWindow(result=None))
        self.assertIsNone(api.open_file_dialog("boot_source"))

    def test_open_file_dialog_error_returns_none(self):
        api = main.Api()
        api.set_window(FakeWindow(error=ValueError("bad filter")))
        self.assertIsNone(api.open_file_dialog("boot_source"))

    @staticmethod
    def _filters_for(api, kind):
        window = FakeWindow(result=None)
        api.set_window(window)
        api.open_file_dialog(kind)
        _, kwargs = window.calls[-1]
        return kwargs["file_types"]


class StorageTests(unittest.TestCase):
    def test_storage_subfolder_cannot_escape(self):
        import backend
        with self.assertRaises(ValueError):
            backend.get_storage_dir("..\\..\\Windows")
        with self.assertRaises(ValueError):
            backend.get_storage_dir("CON")


if __name__ == "__main__":
    unittest.main()
