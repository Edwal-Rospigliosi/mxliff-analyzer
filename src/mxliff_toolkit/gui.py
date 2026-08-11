# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edwal Rospigliosi

"""Tkinter user interface for MXLIFF Toolkit."""

import sys
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from .about import show_about
from .config import load_app_config, save_json
from .constants import (
    APP_NAME,
    CONFIG_FILE,
    MATCH_BUCKET_ORDER,
)
from .exporters import export_csv as write_csv
from .exporters import export_xlsx as write_xlsx
from .exporters import export_repetitions_csv, export_repetitions_xlsx
from .history import format_history, save_snapshot as persist_snapshot
from .models import FileStatistics
from .statistics import analyze_file, combine
from .repetitions import RepetitionOptions, analyze_repetitions, repetition_summary


class MXLIFFToolkitApp:
    def __init__(self, root):
        self.root = root
        self.results: list[FileStatistics] = []
        self.summary: FileStatistics | None = None
        self.current_paths: list[Path] = []
        self.config = load_app_config(CONFIG_FILE, {"last_folder": "", "wph": 450})
        self.repetition_groups = []

        root.title(APP_NAME)
        root.geometry("980x720")
        root.minsize(850, 620)

        self.make_ui()

        # Command-line file/folder handling lets Windows users drag MXLIFFs onto
        # a launcher/shortcut that passes file names as command-line arguments.
        args = [Path(a) for a in sys.argv[1:] if Path(a).exists()]
        if args:
            self.load_paths(args)

    def make_ui(self):
        menubar = tk.Menu(self.root)
        help_menu = tk.Menu(menubar, tearoff=False)
        help_menu.add_command(label="About MXLIFF Toolkit", command=lambda: show_about(self.root))
        menubar.add_cascade(label="Help", menu=help_menu)
        self.root.config(menu=menubar)

        top = ttk.Frame(self.root, padding=8)
        top.pack(fill="x")

        ttk.Button(top, text="Open MXLIFF(s)…", command=self.open_files).pack(side="left")
        ttk.Button(top, text="Analyze Folder…", command=self.open_folder).pack(side="left", padx=(6, 0))
        ttk.Button(top, text="Copy Summary", command=self.copy_summary).pack(side="left", padx=(6, 0))
        ttk.Button(top, text="Export CSV", command=self.export_csv).pack(side="left", padx=(6, 0))
        ttk.Button(top, text="Export Excel", command=self.export_xlsx).pack(side="left", padx=(6, 0))
        ttk.Button(top, text="Save Snapshot", command=self.save_snapshot).pack(side="left", padx=(6, 0))

        rate = ttk.Frame(self.root, padding=(8, 0, 8, 8))
        rate.pack(fill="x")
        ttk.Label(rate, text="Words/hour:").pack(side="left")
        self.wph = tk.StringVar(value=str(self.config.get("wph", 450)))
        ttk.Entry(rate, width=8, textvariable=self.wph).pack(side="left", padx=(4, 10))
        self.time_label = ttk.Label(rate, text="Remaining time: —")
        self.time_label.pack(side="left")

        self.progress = ttk.Progressbar(self.root, maximum=100)
        self.progress.pack(fill="x", padx=8, pady=(0, 8))

        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        summary_frame = ttk.Frame(notebook)
        matches_frame = ttk.Frame(notebook)
        files_frame = ttk.Frame(notebook)
        repetitions_frame = ttk.Frame(notebook)
        history_frame = ttk.Frame(notebook)
        notebook.add(summary_frame, text="Summary")
        notebook.add(matches_frame, text="TM / Match breakdown")
        notebook.add(files_frame, text="Files")
        notebook.add(repetitions_frame, text="Repetitions")
        notebook.add(history_frame, text="History")

        self.summary_text = tk.Text(summary_frame, font=("Consolas", 11), wrap="none")
        self.summary_text.pack(fill="both", expand=True)

        cols = ("category", "segments", "words", "remaining_segments", "remaining_words")
        self.match_tree = ttk.Treeview(matches_frame, columns=cols, show="headings")
        headings = {
            "category": "Category",
            "segments": "Unlocked segments",
            "words": "Unlocked words",
            "remaining_segments": "Remaining segs",
            "remaining_words": "Remaining words",
        }
        for column in cols:
            self.match_tree.heading(column, text=headings[column])
            self.match_tree.column(
                column,
                width=150 if column != "category" else 190,
                anchor="e" if column != "category" else "w",
            )
        self.match_tree.pack(fill="both", expand=True)

        fcols = ("file", "unlocked", "locked", "confirmed", "partial", "remaining", "words_remaining")
        self.files_tree = ttk.Treeview(files_frame, columns=fcols, show="headings")
        fheads = {
            "file": "File",
            "unlocked": "Unlocked segs",
            "locked": "Locked segs",
            "confirmed": "Confirmed",
            "partial": "Partial",
            "remaining": "Remaining segs",
            "words_remaining": "Remaining words",
        }
        for column in fcols:
            self.files_tree.heading(column, text=fheads[column])
            self.files_tree.column(
                column,
                width=125 if column != "file" else 300,
                anchor="e" if column != "file" else "w",
            )
        self.files_tree.pack(fill="both", expand=True)

        # Repetition Explorer
        rep_controls = ttk.Frame(repetitions_frame, padding=8)
        rep_controls.pack(fill="x")

        self.rep_ignore_locked = tk.BooleanVar(value=True)
        self.rep_ignore_case = tk.BooleanVar(value=False)
        self.rep_ignore_punctuation = tk.BooleanVar(value=False)
        self.rep_only_inconsistent = tk.BooleanVar(value=False)
        self.rep_minimum = tk.IntVar(value=2)

        ttk.Checkbutton(rep_controls, text="Ignore locked", variable=self.rep_ignore_locked).pack(side="left")
        ttk.Checkbutton(rep_controls, text="Ignore case", variable=self.rep_ignore_case).pack(side="left", padx=(8, 0))
        ttk.Checkbutton(rep_controls, text="Ignore punctuation", variable=self.rep_ignore_punctuation).pack(side="left", padx=(8, 0))
        ttk.Checkbutton(rep_controls, text="Only inconsistent translations", variable=self.rep_only_inconsistent).pack(side="left", padx=(8, 0))
        ttk.Label(rep_controls, text="Minimum:").pack(side="left", padx=(12, 4))
        ttk.Spinbox(rep_controls, from_=2, to=999, width=5, textvariable=self.rep_minimum).pack(side="left")
        ttk.Button(rep_controls, text="Refresh", command=self.refresh_repetitions).pack(side="left", padx=(8, 0))
        ttk.Button(rep_controls, text="Export CSV", command=self.export_repetitions_csv).pack(side="left", padx=(8, 0))
        ttk.Button(rep_controls, text="Export Excel", command=self.export_repetitions_xlsx).pack(side="left", padx=(8, 0))

        self.rep_summary_label = ttk.Label(repetitions_frame, text="Open an MXLIFF file to analyze repetitions.", padding=(8, 0, 8, 8))
        self.rep_summary_label.pack(fill="x")

        rep_pane = ttk.Panedwindow(repetitions_frame, orient="vertical")
        rep_pane.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        rep_top = ttk.Frame(rep_pane)
        rep_bottom = ttk.Frame(rep_pane)
        rep_pane.add(rep_top, weight=3)
        rep_pane.add(rep_bottom, weight=2)

        rep_cols = ("occurrences", "translations", "status", "repeated_words", "source")
        self.rep_tree = ttk.Treeview(rep_top, columns=rep_cols, show="headings", selectmode="browse")
        rep_heads = {
            "occurrences": "Occurrences",
            "translations": "Translations",
            "status": "Consistency",
            "repeated_words": "Repeated words",
            "source": "Source text",
        }
        rep_widths = {"occurrences": 95, "translations": 95, "status": 105, "repeated_words": 110, "source": 520}
        for column in rep_cols:
            self.rep_tree.heading(column, text=rep_heads[column])
            self.rep_tree.column(column, width=rep_widths[column], anchor="w" if column == "source" else "center")
        rep_scroll = ttk.Scrollbar(rep_top, orient="vertical", command=self.rep_tree.yview)
        self.rep_tree.configure(yscrollcommand=rep_scroll.set)
        self.rep_tree.pack(side="left", fill="both", expand=True)
        rep_scroll.pack(side="right", fill="y")
        self.rep_tree.bind("<<TreeviewSelect>>", self.show_repetition_details)
        self.rep_tree.bind("<Double-1>", self.show_repetition_details)

        self.rep_source_label = ttk.Label(rep_bottom, text="Select a repeated source segment above.", wraplength=900, justify="left", padding=(0, 4, 0, 6))
        self.rep_source_label.pack(fill="x")
        detail_cols = ("file", "segment", "locked", "target")
        self.rep_detail_tree = ttk.Treeview(rep_bottom, columns=detail_cols, show="headings")
        detail_heads = {"file": "File", "segment": "Segment ID", "locked": "Locked", "target": "Target"}
        detail_widths = {"file": 220, "segment": 100, "locked": 70, "target": 520}
        for column in detail_cols:
            self.rep_detail_tree.heading(column, text=detail_heads[column])
            self.rep_detail_tree.column(column, width=detail_widths[column], anchor="w")
        detail_scroll = ttk.Scrollbar(rep_bottom, orient="vertical", command=self.rep_detail_tree.yview)
        self.rep_detail_tree.configure(yscrollcommand=detail_scroll.set)
        self.rep_detail_tree.pack(side="left", fill="both", expand=True)
        detail_scroll.pack(side="right", fill="y")

        self.history_text = tk.Text(history_frame, font=("Consolas", 10), wrap="none")
        self.history_text.pack(fill="both", expand=True)
        self.refresh_history()

        status = ttk.Label(
            self.root,
            text="Tip: you can also drag one or more .mxliff files onto a Windows shortcut that launches this program.",
            padding=(8, 0, 8, 8),
        )
        status.pack(fill="x")

    def last_dir(self) -> str:
        path = self.config.get("last_folder", "")
        return path if path and Path(path).exists() else str(Path.home())

    def set_last(self, path) -> None:
        p = Path(path)
        self.config["last_folder"] = str(p if p.is_dir() else p.parent)
        try:
            self.config["wph"] = int(float(self.wph.get()))
        except Exception:
            pass
        save_json(CONFIG_FILE, self.config)

    def open_files(self) -> None:
        paths = filedialog.askopenfilenames(
            title="Select MXLIFF files",
            initialdir=self.last_dir(),
            filetypes=[("Memsource/Phrase MXLIFF", "*.mxliff"), ("All files", "*.*")],
        )
        if paths:
            self.load_paths([Path(p) for p in paths])

    def open_folder(self) -> None:
        folder = filedialog.askdirectory(title="Select folder", initialdir=self.last_dir())
        if not folder:
            return
        paths = sorted(Path(folder).glob("*.mxliff"))
        if not paths:
            messagebox.showinfo(APP_NAME, "No .mxliff files were found in that folder.")
            return
        self.load_paths(paths)

    def load_paths(self, paths) -> None:
        expanded = []
        for p in paths:
            p = Path(p)
            if p.is_dir():
                expanded.extend(sorted(p.glob("*.mxliff")))
            elif p.suffix.lower() == ".mxliff":
                expanded.append(p)

        if not expanded:
            messagebox.showinfo(APP_NAME, "No MXLIFF files selected.")
            return

        try:
            self.results = [analyze_file(p) for p in expanded]
        except Exception as exc:
            messagebox.showerror("Could not analyze file", str(exc))
            return

        self.current_paths = expanded
        self.summary = combine(
            self.results,
            "TOTAL" if len(self.results) > 1 else self.results[0].file,
        )
        self.set_last(expanded[0])
        self.render()
        self.refresh_repetitions()

    def progress_percent(self) -> float:
        return self.summary.progress_percent if self.summary else 0.0

    def render(self) -> None:
        summary = self.summary
        if not summary:
            return

        pct = self.progress_percent()
        self.progress["value"] = pct

        try:
            wph = float(self.wph.get())
            hours = summary.remaining_words / wph if wph > 0 else 0
            h = int(hours)
            mins = round((hours - h) * 60)
            self.time_label.config(text=f"Remaining time: about {h} h {mins:02d} min at {wph:g} wph")
        except Exception:
            self.time_label.config(text="Remaining time: enter a valid words/hour rate")

        txt = (
            f"{'FILE' if len(self.results) == 1 else 'FILES'}\n"
            f"{summary.file if len(self.results) == 1 else str(len(self.results)) + ' MXLIFF files'}\n\n"
            f"SEGMENTS\n"
            f"  Total in MXLIFF : {summary.total_segments:,}\n"
            f"  Locked          : {summary.locked_segments:,}\n"
            f"  Unlocked        : {summary.unlocked_segments:,}\n"
            f"  Confirmed       : {summary.confirmed_segments:,}\n"
            f"  Partial         : {summary.partial_segments:,}\n"
            f"  Remaining       : {summary.remaining_segments:,}\n\n"
            f"WORDS (UNLOCKED WORKLOAD)\n"
            f"  Total unlocked  : {summary.unlocked_words:,}\n"
            f"  Confirmed       : {summary.confirmed_words:,}\n"
            f"  Partial         : {summary.partial_words:,}\n"
            f"  Remaining       : {summary.remaining_words:,}\n\n"
            f"PROGRESS\n"
            f"  {pct:.1f}% complete (confirmed + partial)\n\n"
            f"NOTE\n"
            f"  Locked segments are excluded from workload totals.\n"
            f"  Word counting is a practical whitespace-token count and may differ\n"
            f"  slightly from Phrase's proprietary counting rules.\n"
        )
        self.summary_text.delete("1.0", "end")
        self.summary_text.insert("1.0", txt)

        for row in self.match_tree.get_children():
            self.match_tree.delete(row)
        for category in MATCH_BUCKET_ORDER:
            bucket = summary.buckets.get(category)
            self.match_tree.insert(
                "",
                "end",
                values=(
                    category,
                    bucket.segments if bucket else 0,
                    bucket.words if bucket else 0,
                    bucket.remaining_segments if bucket else 0,
                    bucket.remaining_words if bucket else 0,
                ),
            )

        for row in self.files_tree.get_children():
            self.files_tree.delete(row)
        for result in self.results:
            self.files_tree.insert(
                "",
                "end",
                values=(
                    result.file,
                    result.unlocked_segments,
                    result.locked_segments,
                    result.confirmed_segments,
                    result.partial_segments,
                    result.remaining_segments,
                    result.remaining_words,
                ),
            )

    def summary_for_clipboard(self) -> str:
        return self.summary_text.get("1.0", "end").strip()

    def copy_summary(self) -> None:
        if not self.summary:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(self.summary_for_clipboard())
        self.root.update()
        messagebox.showinfo(APP_NAME, "Summary copied to the clipboard.")

    def export_csv(self) -> None:
        if not self.results:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialdir=self.last_dir(),
            initialfile="mxliff_statistics.csv",
            filetypes=[("CSV", "*.csv")],
        )
        if not path:
            return
        write_csv(path, self.results)
        messagebox.showinfo(APP_NAME, f"CSV exported:\n{path}")

    def export_xlsx(self) -> None:
        if not self.results or not self.summary:
            return
        try:
            import openpyxl  # noqa: F401
        except ImportError:
            messagebox.showinfo(
                APP_NAME,
                "Excel export needs openpyxl.\n\nInstall it with:\n\npip install openpyxl\n\nCSV export works without it.",
            )
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            initialdir=self.last_dir(),
            initialfile="mxliff_statistics.xlsx",
            filetypes=[("Excel workbook", "*.xlsx")],
        )
        if not path:
            return

        write_xlsx(path, self.results, self.summary)
        messagebox.showinfo(APP_NAME, f"Excel workbook exported:\n{path}")

    def _repetition_options(self) -> RepetitionOptions:
        try:
            minimum = max(2, int(self.rep_minimum.get()))
        except Exception:
            minimum = 2
        return RepetitionOptions(
            ignore_locked=bool(self.rep_ignore_locked.get()),
            ignore_case=bool(self.rep_ignore_case.get()),
            ignore_punctuation=bool(self.rep_ignore_punctuation.get()),
            minimum_occurrences=minimum,
            only_inconsistent=bool(self.rep_only_inconsistent.get()),
        )

    def refresh_repetitions(self) -> None:
        if not self.current_paths:
            return
        try:
            self.repetition_groups = analyze_repetitions(self.current_paths, self._repetition_options())
        except Exception as exc:
            messagebox.showerror("Could not analyze repetitions", str(exc))
            return

        for row in self.rep_tree.get_children():
            self.rep_tree.delete(row)
        for row in self.rep_detail_tree.get_children():
            self.rep_detail_tree.delete(row)
        self.rep_source_label.config(text="Select a repeated source segment above.")

        for index, group in enumerate(self.repetition_groups):
            self.rep_tree.insert(
                "",
                "end",
                iid=str(index),
                values=(
                    group.count,
                    group.translation_count,
                    "Inconsistent" if group.inconsistent else "Consistent",
                    group.repeated_words,
                    group.source,
                ),
            )

        figures = repetition_summary(self.repetition_groups)
        self.rep_summary_label.config(
            text=(
                f"{figures['groups']:,} repeated source groups | "
                f"{figures['repeated_occurrences']:,} repeated occurrences | "
                f"{figures['repeated_words']:,} repeated words | "
                f"{figures['inconsistent_groups']:,} groups with inconsistent translations"
            )
        )

    def show_repetition_details(self, event=None) -> None:
        selection = self.rep_tree.selection()
        if not selection:
            return
        try:
            group = self.repetition_groups[int(selection[0])]
        except (ValueError, IndexError):
            return

        self.rep_source_label.config(text=f"Source: {group.source}")
        for row in self.rep_detail_tree.get_children():
            self.rep_detail_tree.delete(row)
        for occurrence in group.occurrences:
            self.rep_detail_tree.insert(
                "",
                "end",
                values=(
                    occurrence.file,
                    occurrence.segment_id,
                    "Yes" if occurrence.locked else "No",
                    occurrence.target,
                ),
            )

    def export_repetitions_csv(self) -> None:
        if not self.repetition_groups:
            messagebox.showinfo(APP_NAME, "No repetitions are currently displayed.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialdir=self.last_dir(),
            initialfile="mxliff_repetitions.csv",
            filetypes=[("CSV", "*.csv")],
        )
        if path:
            export_repetitions_csv(path, self.repetition_groups)
            messagebox.showinfo(APP_NAME, f"Repetition report exported:\n{path}")

    def export_repetitions_xlsx(self) -> None:
        if not self.repetition_groups:
            messagebox.showinfo(APP_NAME, "No repetitions are currently displayed.")
            return
        try:
            import openpyxl  # noqa: F401
        except ImportError:
            messagebox.showinfo(APP_NAME, "Excel export needs openpyxl.\n\nInstall it with:\n\npip install openpyxl")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            initialdir=self.last_dir(),
            initialfile="mxliff_repetitions.xlsx",
            filetypes=[("Excel workbook", "*.xlsx")],
        )
        if path:
            export_repetitions_xlsx(path, self.repetition_groups)
            messagebox.showinfo(APP_NAME, f"Repetition workbook exported:\n{path}")

    def save_snapshot(self) -> None:
        if not self.summary:
            return
        entry, previous = persist_snapshot(self.current_paths, self.summary)
        self.refresh_history()

        if previous:
            words_done = previous["remaining_words"] - entry["remaining_words"]
            msg = f"Snapshot saved.\n\nSince the previous snapshot for this job:\n{words_done:+,} fewer remaining words."
        else:
            msg = "Snapshot saved. This is the first snapshot for this job."
        messagebox.showinfo(APP_NAME, msg)

    def refresh_history(self) -> None:
        self.history_text.delete("1.0", "end")
        self.history_text.insert("1.0", format_history())
