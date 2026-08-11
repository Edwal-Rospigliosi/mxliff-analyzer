
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import xml.etree.ElementTree as ET
import re, os, sys, csv, json
from pathlib import Path
from datetime import datetime

APP_NAME = "MXLIFF Stats Companion"
CONFIG_DIR = Path(os.getenv("APPDATA", Path.home())) / "MXLIFFStatsCompanion"
CONFIG_FILE = CONFIG_DIR / "config.json"
HISTORY_FILE = CONFIG_DIR / "history.json"

MS_NS = "http://www.memsource.com/mxlf/2.0"

def lname(tag):
    return tag.split("}", 1)[1] if "}" in tag else tag

def attrs_local(elem):
    return {lname(k): v for k, v in elem.attrib.items()}

def recursive_text(elem):
    if elem is None:
        return ""
    parts = [elem.text or ""]
    for child in elem:
        parts.append(recursive_text(child))
        parts.append(child.tail or "")
    return "".join(parts)

def count_words(text):
    # Practical whitespace-token count. Phrase may differ slightly in punctuation,
    # tags, CJK, numbers, etc.; segment/status selection is taken from the MXLIFF.
    return len(re.findall(r"\S+", text or ""))

def locked_from_attrs(a):
    return (
        str(a.get("locked", "")).lower() == "true"
        or str(a.get("translate", "")).lower() == "no"
        or str(a.get("locked-by", "")).strip() not in ("", "null", "None")
    )

def match_bucket(a):
    origin = str(a.get("trans-origin", "null")).lower()
    try:
        score = float(a.get("score", 0) or 0)
    except Exception:
        score = 0.0

    if origin == "nt":
        return "Non-translatable"
    if score >= 1.005:
        return "Context match"
    if score >= 0.9995:
        return "100%"
    if score >= 0.95:
        return "95–99%"
    if score >= 0.85:
        return "85–94%"
    if score >= 0.75:
        return "75–84%"
    if score >= 0.50:
        return "50–74%"
    return "New / no TM"

def confirmation(a):
    try:
        c = int(float(a.get("confirmed", 0) or 0))
    except Exception:
        c = 0
    if c >= 2:
        return "Confirmed"
    if c == 1:
        return "Partial"
    return "Unconfirmed"

def analyze_file(path):
    path = Path(path)
    root = ET.parse(path).getroot()

    result = {
        "file": path.name,
        "path": str(path),
        "total_segments": 0,
        "locked_segments": 0,
        "locked_words": 0,
        "unlocked_segments": 0,
        "unlocked_words": 0,
        "confirmed_segments": 0,
        "partial_segments": 0,
        "remaining_segments": 0,
        "confirmed_words": 0,
        "partial_words": 0,
        "remaining_words": 0,
        "buckets": {}
    }

    bucket_names = [
        "Context match", "100%", "95–99%", "85–94%",
        "75–84%", "50–74%", "New / no TM", "Non-translatable"
    ]
    for b in bucket_names:
        result["buckets"][b] = {"segments": 0, "words": 0, "remaining_segments": 0, "remaining_words": 0}

    for tu in root.iter():
        if lname(tu.tag) != "trans-unit":
            continue

        a = attrs_local(tu)
        result["total_segments"] += 1

        source = None
        for child in tu:
            if lname(child.tag) == "source":
                source = child
                break

        words = count_words(recursive_text(source))
        is_locked = locked_from_attrs(a)

        if is_locked:
            result["locked_segments"] += 1
            result["locked_words"] += words
            continue

        result["unlocked_segments"] += 1
        result["unlocked_words"] += words

        state = confirmation(a)
        bucket = match_bucket(a)
        bd = result["buckets"][bucket]
        bd["segments"] += 1
        bd["words"] += words

        if state == "Confirmed":
            result["confirmed_segments"] += 1
            result["confirmed_words"] += words
        elif state == "Partial":
            result["partial_segments"] += 1
            result["partial_words"] += words
        else:
            result["remaining_segments"] += 1
            result["remaining_words"] += words
            bd["remaining_segments"] += 1
            bd["remaining_words"] += words

    return result

def combine(results, label="TOTAL"):
    total = {
        "file": label, "path": "",
        "total_segments": 0, "locked_segments": 0, "locked_words": 0,
        "unlocked_segments": 0, "unlocked_words": 0,
        "confirmed_segments": 0, "partial_segments": 0, "remaining_segments": 0,
        "confirmed_words": 0, "partial_words": 0, "remaining_words": 0,
        "buckets": {}
    }
    keys = [k for k in total if k not in ("file", "path", "buckets")]
    for r in results:
        for k in keys:
            total[k] += r[k]
        for b, d in r["buckets"].items():
            dst = total["buckets"].setdefault(b, {"segments":0,"words":0,"remaining_segments":0,"remaining_words":0})
            for k in dst:
                dst[k] += d[k]
    return total

def load_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return default

def save_json(path, obj):
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")

class App:
    def __init__(self, root):
        self.root = root
        self.results = []
        self.summary = None
        self.current_paths = []
        self.config = load_json(CONFIG_FILE, {"last_folder": "", "wph": 450})

        root.title(APP_NAME)
        root.geometry("980x720")
        root.minsize(850, 620)

        self.make_ui()

        # Command-line file/folder handling lets Windows users drag MXLIFFs onto
        # the .py file or onto a shortcut pointing to it.
        args = [Path(a) for a in sys.argv[1:] if Path(a).exists()]
        if args:
            self.load_paths(args)

    def make_ui(self):
        top = ttk.Frame(self.root, padding=8)
        top.pack(fill="x")

        ttk.Button(top, text="Open MXLIFF(s)…", command=self.open_files).pack(side="left")
        ttk.Button(top, text="Analyze Folder…", command=self.open_folder).pack(side="left", padx=(6,0))
        ttk.Button(top, text="Copy Summary", command=self.copy_summary).pack(side="left", padx=(6,0))
        ttk.Button(top, text="Export CSV", command=self.export_csv).pack(side="left", padx=(6,0))
        ttk.Button(top, text="Export Excel", command=self.export_xlsx).pack(side="left", padx=(6,0))
        ttk.Button(top, text="Save Snapshot", command=self.save_snapshot).pack(side="left", padx=(6,0))

        rate = ttk.Frame(self.root, padding=(8,0,8,8))
        rate.pack(fill="x")
        ttk.Label(rate, text="Words/hour:").pack(side="left")
        self.wph = tk.StringVar(value=str(self.config.get("wph", 450)))
        ttk.Entry(rate, width=8, textvariable=self.wph).pack(side="left", padx=(4,10))
        self.time_label = ttk.Label(rate, text="Remaining time: —")
        self.time_label.pack(side="left")

        self.progress = ttk.Progressbar(self.root, maximum=100)
        self.progress.pack(fill="x", padx=8, pady=(0,8))

        notebook = ttk.Notebook(self.root)
        notebook.pack(fill="both", expand=True, padx=8, pady=(0,8))

        summary_frame = ttk.Frame(notebook)
        matches_frame = ttk.Frame(notebook)
        files_frame = ttk.Frame(notebook)
        history_frame = ttk.Frame(notebook)
        notebook.add(summary_frame, text="Summary")
        notebook.add(matches_frame, text="TM / Match breakdown")
        notebook.add(files_frame, text="Files")
        notebook.add(history_frame, text="History")

        self.summary_text = tk.Text(summary_frame, font=("Consolas", 11), wrap="none")
        self.summary_text.pack(fill="both", expand=True)

        cols = ("category","segments","words","remaining_segments","remaining_words")
        self.match_tree = ttk.Treeview(matches_frame, columns=cols, show="headings")
        headings = {
            "category":"Category","segments":"Unlocked segments","words":"Unlocked words",
            "remaining_segments":"Remaining segs","remaining_words":"Remaining words"
        }
        for c in cols:
            self.match_tree.heading(c, text=headings[c])
            self.match_tree.column(c, width=150 if c!="category" else 190, anchor="e" if c!="category" else "w")
        self.match_tree.pack(fill="both", expand=True)

        fcols = ("file","unlocked","locked","confirmed","partial","remaining","words_remaining")
        self.files_tree = ttk.Treeview(files_frame, columns=fcols, show="headings")
        fheads = {
            "file":"File","unlocked":"Unlocked segs","locked":"Locked segs",
            "confirmed":"Confirmed","partial":"Partial","remaining":"Remaining segs",
            "words_remaining":"Remaining words"
        }
        for c in fcols:
            self.files_tree.heading(c, text=fheads[c])
            self.files_tree.column(c, width=125 if c!="file" else 300, anchor="e" if c!="file" else "w")
        self.files_tree.pack(fill="both", expand=True)

        self.history_text = tk.Text(history_frame, font=("Consolas", 10), wrap="none")
        self.history_text.pack(fill="both", expand=True)
        self.refresh_history()

        status = ttk.Label(self.root,
            text="Tip: you can also drag one or more .mxliff files onto a Windows shortcut that launches this script.",
            padding=(8,0,8,8))
        status.pack(fill="x")

    def last_dir(self):
        p = self.config.get("last_folder", "")
        return p if p and Path(p).exists() else str(Path.home())

    def set_last(self, path):
        p = Path(path)
        self.config["last_folder"] = str(p if p.is_dir() else p.parent)
        try:
            self.config["wph"] = int(float(self.wph.get()))
        except Exception:
            pass
        save_json(CONFIG_FILE, self.config)

    def open_files(self):
        paths = filedialog.askopenfilenames(
            title="Select MXLIFF files",
            initialdir=self.last_dir(),
            filetypes=[("Memsource/Phrase MXLIFF","*.mxliff"),("All files","*.*")]
        )
        if paths:
            self.load_paths([Path(p) for p in paths])

    def open_folder(self):
        folder = filedialog.askdirectory(title="Select folder", initialdir=self.last_dir())
        if not folder:
            return
        paths = sorted(Path(folder).glob("*.mxliff"))
        if not paths:
            messagebox.showinfo(APP_NAME, "No .mxliff files were found in that folder.")
            return
        self.load_paths(paths)

    def load_paths(self, paths):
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
        except Exception as e:
            messagebox.showerror("Could not analyze file", str(e))
            return

        self.current_paths = expanded
        self.summary = combine(self.results, "TOTAL" if len(self.results)>1 else self.results[0]["file"])
        self.set_last(expanded[0])
        self.render()

    def progress_percent(self):
        if not self.summary or not self.summary["unlocked_words"]:
            return 0
        # Treat Partial as already handled for practical workload tracking.
        done = self.summary["confirmed_words"] + self.summary["partial_words"]
        return done / self.summary["unlocked_words"] * 100

    def render(self):
        s = self.summary
        if not s:
            return

        pct = self.progress_percent()
        self.progress["value"] = pct

        try:
            wph = float(self.wph.get())
            hours = s["remaining_words"]/wph if wph > 0 else 0
            h = int(hours)
            mins = round((hours-h)*60)
            self.time_label.config(text=f"Remaining time: about {h} h {mins:02d} min at {wph:g} wph")
        except Exception:
            self.time_label.config(text="Remaining time: enter a valid words/hour rate")

        txt = (
            f"{'FILE' if len(self.results)==1 else 'FILES'}\n"
            f"{s['file'] if len(self.results)==1 else str(len(self.results)) + ' MXLIFF files'}\n\n"
            f"SEGMENTS\n"
            f"  Total in MXLIFF : {s['total_segments']:,}\n"
            f"  Locked          : {s['locked_segments']:,}\n"
            f"  Unlocked        : {s['unlocked_segments']:,}\n"
            f"  Confirmed       : {s['confirmed_segments']:,}\n"
            f"  Partial         : {s['partial_segments']:,}\n"
            f"  Remaining       : {s['remaining_segments']:,}\n\n"
            f"WORDS (UNLOCKED WORKLOAD)\n"
            f"  Total unlocked  : {s['unlocked_words']:,}\n"
            f"  Confirmed       : {s['confirmed_words']:,}\n"
            f"  Partial         : {s['partial_words']:,}\n"
            f"  Remaining       : {s['remaining_words']:,}\n\n"
            f"PROGRESS\n"
            f"  {pct:.1f}% complete (confirmed + partial)\n\n"
            f"NOTE\n"
            f"  Locked segments are excluded from workload totals.\n"
            f"  Word counting is a practical whitespace-token count and may differ\n"
            f"  slightly from Phrase's proprietary counting rules.\n"
        )
        self.summary_text.delete("1.0","end")
        self.summary_text.insert("1.0", txt)

        for row in self.match_tree.get_children():
            self.match_tree.delete(row)
        order = ["Context match","100%","95–99%","85–94%","75–84%","50–74%","New / no TM","Non-translatable"]
        for b in order:
            d = s["buckets"].get(b, {})
            self.match_tree.insert("", "end", values=(
                b, d.get("segments",0), d.get("words",0),
                d.get("remaining_segments",0), d.get("remaining_words",0)
            ))

        for row in self.files_tree.get_children():
            self.files_tree.delete(row)
        for r in self.results:
            self.files_tree.insert("", "end", values=(
                r["file"], r["unlocked_segments"], r["locked_segments"],
                r["confirmed_segments"], r["partial_segments"],
                r["remaining_segments"], r["remaining_words"]
            ))

    def summary_for_clipboard(self):
        return self.summary_text.get("1.0","end").strip()

    def copy_summary(self):
        if not self.summary:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(self.summary_for_clipboard())
        self.root.update()
        messagebox.showinfo(APP_NAME, "Summary copied to the clipboard.")

    def export_rows(self):
        rows = []
        for r in self.results:
            rows.append({
                "File": r["file"],
                "Total segments": r["total_segments"],
                "Locked segments": r["locked_segments"],
                "Unlocked segments": r["unlocked_segments"],
                "Confirmed segments": r["confirmed_segments"],
                "Partial segments": r["partial_segments"],
                "Remaining segments": r["remaining_segments"],
                "Unlocked words": r["unlocked_words"],
                "Confirmed words": r["confirmed_words"],
                "Partial words": r["partial_words"],
                "Remaining words": r["remaining_words"],
                "Progress %": round(((r["confirmed_words"]+r["partial_words"])/r["unlocked_words"]*100) if r["unlocked_words"] else 0, 1)
            })
        return rows

    def export_csv(self):
        if not self.results:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            initialdir=self.last_dir(),
            initialfile="mxliff_statistics.csv",
            filetypes=[("CSV","*.csv")]
        )
        if not path:
            return
        rows = self.export_rows()
        with open(path,"w",newline="",encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        messagebox.showinfo(APP_NAME, f"CSV exported:\n{path}")

    def export_xlsx(self):
        if not self.results:
            return
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font
        except ImportError:
            messagebox.showinfo(
                APP_NAME,
                "Excel export needs openpyxl.\n\nInstall it with:\n\npip install openpyxl\n\nCSV export works without it."
            )
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            initialdir=self.last_dir(),
            initialfile="mxliff_statistics.xlsx",
            filetypes=[("Excel workbook","*.xlsx")]
        )
        if not path:
            return

        wb = Workbook()
        ws = wb.active
        ws.title = "Files"
        rows = self.export_rows()
        headers = list(rows[0].keys())
        ws.append(headers)
        for c in ws[1]:
            c.font = Font(bold=True)
        for r in rows:
            ws.append([r[h] for h in headers])

        ws2 = wb.create_sheet("TM breakdown")
        ws2.append(["Category","Unlocked segments","Unlocked words","Remaining segments","Remaining words"])
        for c in ws2[1]:
            c.font = Font(bold=True)
        for b, d in self.summary["buckets"].items():
            ws2.append([b,d["segments"],d["words"],d["remaining_segments"],d["remaining_words"]])

        wb.save(path)
        messagebox.showinfo(APP_NAME, f"Excel workbook exported:\n{path}")

    def save_snapshot(self):
        if not self.summary:
            return
        history = load_json(HISTORY_FILE, [])
        identity = "|".join(sorted(str(Path(p).resolve()) for p in self.current_paths))
        entry = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "identity": identity,
            "files": [Path(p).name for p in self.current_paths],
            "remaining_words": self.summary["remaining_words"],
            "confirmed_words": self.summary["confirmed_words"],
            "partial_words": self.summary["partial_words"],
            "unlocked_words": self.summary["unlocked_words"],
            "remaining_segments": self.summary["remaining_segments"]
        }

        previous = next((x for x in reversed(history) if x.get("identity")==identity), None)
        history.append(entry)
        save_json(HISTORY_FILE, history[-500:])
        self.refresh_history()

        if previous:
            words_done = previous["remaining_words"] - entry["remaining_words"]
            msg = f"Snapshot saved.\n\nSince the previous snapshot for this job:\n{words_done:+,} fewer remaining words."
        else:
            msg = "Snapshot saved. This is the first snapshot for this job."
        messagebox.showinfo(APP_NAME, msg)

    def refresh_history(self):
        history = load_json(HISTORY_FILE, [])
        lines = ["RECENT SNAPSHOTS\n"]
        for e in reversed(history[-50:]):
            files = ", ".join(e.get("files", []))
            lines.append(
                f"{e.get('timestamp','')}  |  remaining {e.get('remaining_words',0):,} words"
                f"  |  {e.get('remaining_segments',0):,} segs  |  {files}"
            )
        self.history_text.delete("1.0","end")
        self.history_text.insert("1.0","\n".join(lines))

def main():
    try:
        # True in-window drag/drop when the optional package is available.
        from tkinterdnd2 import TkinterDnD, DND_FILES
        root = TkinterDnD.Tk()
        app = App(root)
        def drop(event):
            try:
                paths = [Path(x) for x in root.tk.splitlist(event.data)]
                app.load_paths(paths)
            except Exception as e:
                messagebox.showerror(APP_NAME, str(e))
        root.drop_target_register(DND_FILES)
        root.dnd_bind("<<Drop>>", drop)
    except ImportError:
        root = tk.Tk()
        app = App(root)

    root.mainloop()

if __name__ == "__main__":
    main()
