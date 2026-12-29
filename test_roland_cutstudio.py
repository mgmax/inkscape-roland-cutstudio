# SPDX-License-Identifier: GPL-2.0-or-later
import unittest
from contextlib import redirect_stderr
from io import StringIO
from unittest.mock import patch

import roland_cutstudio as plugin


@patch.object(plugin.os, "name", "nt")
@patch.object(plugin, "Popen")
class WindowsImportTests(unittest.TestCase):
    eps = r"C:\My drawings\test.cutstudio.eps"
    exe = r"C:\Program Files\CutStudio\CutStudio.exe"

    def test_missing_cutstudio_reports_export_path(self, launch):
        with patch.dict(plugin.os.environ, {"PATH": "unrelated-path-entry"}), \
                patch.object(plugin.os.path, "isfile", return_value=False), \
                redirect_stderr(StringIO()) as output:
            plugin.open_in_cutstudio(self.eps)

        launch.assert_not_called()
        self.assertIn(self.eps, output.getvalue())
        self.assertIn("File -> Import", output.getvalue())
        self.assertIn("CutStudio.exe", output.getvalue())
        self.assertNotIn("unrelated-path-entry", output.getvalue())
        self.assertNotIn("wine", output.getvalue())

    def test_launch_error_reports_export_path_and_reason(self, launch):
        launch.side_effect = PermissionError("Access denied")
        with patch.object(plugin, "which", return_value=self.exe), redirect_stderr(StringIO()) as output:
            plugin.open_in_cutstudio(self.eps)

        self.assertIn(self.eps, output.getvalue())
        self.assertIn("Access denied", output.getvalue())

    def test_installed_cutstudio_imports_without_warning(self, launch):
        with patch.object(plugin, "which", return_value=self.exe), redirect_stderr(StringIO()) as output:
            plugin.open_in_cutstudio(self.eps)

        launch.assert_called_once_with([self.exe, "/import", self.eps], creationflags=8, close_fds=True)
        self.assertEqual("", output.getvalue())


class WineImportTests(unittest.TestCase):
    def test_missing_wine_still_reports_export_path_and_tip(self):
        with patch.object(plugin, "os") as system, patch.object(plugin, "which", return_value=None), \
                redirect_stderr(StringIO()) as output:
            system.name = "posix"
            plugin.open_in_cutstudio("/tmp/drawing.eps")

        self.assertIn("/tmp/drawing.eps", output.getvalue())
        self.assertIn("Tip: On Linux", output.getvalue())
        self.assertIn("Cannot find 'wine'", output.getvalue())
