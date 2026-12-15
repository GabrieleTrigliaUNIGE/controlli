"""Exercise the editor with Tcl variables, without requiring a display."""

import tkinter as tk
import unittest
from unittest.mock import Mock, patch

from app import App
from widgets import RealListFrame, ComplexListFrame


class EditorTests(unittest.TestCase):
    def setUp(self):
        interpreter = tk.Tcl()
        self.editor = editor = App.__new__(App)
        editor.gain = tk.StringVar(interpreter, "1")
        editor.exponent = tk.StringVar(interpreter, "0")
        editor.preview = tk.StringVar(interpreter)
        for value in (editor.gain, editor.exponent):
            value.trace_add("write", editor._refresh_preview)
        for name, cls in (("frame_rz", RealListFrame), ("frame_rp", RealListFrame),
                          ("frame_cz", ComplexListFrame), ("frame_cp", ComplexListFrame)):
            frame = cls.__new__(cls)
            frame.values = []
            frame.listbox = Mock()
            frame.on_change = editor._refresh_preview
            setattr(editor, name, frame)

    def test_preview_tracks_example_and_removal(self):
        editor = self.editor
        editor.load_example()
        self.assertIn("0.1s", editor.preview.get())
        self.assertIn("0.0004s^2", editor.preview.get())
        editor.frame_rz.listbox.curselection.return_value = (0,)
        editor.frame_rz.remove()
        self.assertNotIn("0.1s", editor.preview.get())
        self.assertEqual(editor.preview.get(), editor._build_tf().to_string())

    @patch("app.messagebox.showerror")
    def test_partial_input_and_zero_gain(self, error):
        editor = self.editor
        editor.gain.set("-")
        self.assertIn("Enter", editor.preview.get())
        editor.gain.set("-2,5")
        self.assertIn("-2.5", editor.preview.get())
        editor.gain.set("0")
        self.assertEqual(editor._build_tf(allow_zero_gain=True).K, 0)
        error.assert_not_called()
        self.assertIsNone(editor._build_tf())
        error.assert_called_once()
