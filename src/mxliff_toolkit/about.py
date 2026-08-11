# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edwal Rospigliosi

"""About dialog for MXLIFF Toolkit."""

import tkinter as tk
from tkinter import ttk
import webbrowser

from .constants import APP_NAME, AUTHOR, GITHUB_URL, LICENSE_NAME, VERSION, WEBSITE


def show_about(parent) -> None:
    win = tk.Toplevel(parent)
    win.title(f"About {APP_NAME}")
    win.resizable(False, False)
    win.transient(parent)
    win.grab_set()

    frame = ttk.Frame(win, padding=18)
    frame.pack(fill="both", expand=True)

    ttk.Label(frame, text=APP_NAME, font=("Segoe UI", 16, "bold")).pack(anchor="w")
    ttk.Label(frame, text=f"Version {VERSION}").pack(anchor="w", pady=(0, 10))
    ttk.Label(frame, text=f"Created by {AUTHOR}").pack(anchor="w")

    website = ttk.Label(frame, text=WEBSITE, cursor="hand2")
    website.pack(anchor="w", pady=(2, 8))
    website.bind("<Button-1>", lambda _e: webbrowser.open(WEBSITE))

    ttk.Label(frame, text=f"Copyright © 2026 {AUTHOR}").pack(anchor="w", pady=(4, 0))
    ttk.Label(frame, text=f"Licensed under {LICENSE_NAME}.").pack(anchor="w")
    ttk.Label(
        frame,
        text=(
            "This program is free software: you may redistribute it and/or modify it "
            "under the terms of the GNU General Public License."
        ),
        wraplength=520,
        justify="left",
    ).pack(anchor="w", pady=(8, 8))

    github = ttk.Label(frame, text=GITHUB_URL, cursor="hand2")
    github.pack(anchor="w")
    github.bind("<Button-1>", lambda _e: webbrowser.open(GITHUB_URL))

    ttk.Button(frame, text="Close", command=win.destroy).pack(anchor="e", pady=(16, 0))
