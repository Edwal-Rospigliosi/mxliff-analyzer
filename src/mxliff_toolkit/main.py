# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edwal Rospigliosi

"""Application entry point and optional drag-and-drop setup."""

from pathlib import Path
import tkinter as tk
from tkinter import messagebox

from .constants import APP_NAME
from .gui import MXLIFFToolkitApp


def main() -> None:
    try:
        from tkinterdnd2 import DND_FILES, TkinterDnD

        root = TkinterDnD.Tk()
        app = MXLIFFToolkitApp(root)

        def drop(event):
            try:
                paths = [Path(x) for x in root.tk.splitlist(event.data)]
                app.load_paths(paths)
            except Exception as exc:
                messagebox.showerror(APP_NAME, str(exc))

        root.drop_target_register(DND_FILES)
        root.dnd_bind("<<Drop>>", drop)
    except ImportError:
        root = tk.Tk()
        MXLIFFToolkitApp(root)

    root.mainloop()


if __name__ == "__main__":
    main()
