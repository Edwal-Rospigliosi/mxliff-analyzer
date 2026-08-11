# Refactor migration notes

This package is a structural refactor of `MXLIFF_Stats_Companion.py`.

## Replace the old source tree

1. Back up or commit your current repository first.
2. Copy `launcher.py`, `requirements.txt`, `LICENSE`, and the `src/mxliff_toolkit/` folder into your repository.
3. The old monolithic `src/MXLIFF_Stats_Companion.py` can remain temporarily for comparison, then be removed once the refactored build is tested.
4. Run:

```powershell
python launcher.py
```

5. Test opening a known MXLIFF, folder analysis, CSV export, Excel export and snapshot history.
6. Commit the refactor only after those checks pass.

## Suggested commit

```powershell
git add .
git commit -m "Complete modular architecture refactor"
git push
```

## Modules

- `constants.py` — metadata and paths
- `models.py` — typed dataclasses
- `parser.py` — XML/MXLIFF helper logic
- `statistics.py` — analysis engine
- `config.py` — JSON configuration
- `history.py` — snapshots
- `exporters.py` — CSV/XLSX output
- `about.py` — About dialog
- `gui.py` — Tkinter UI
- `main.py` — startup and drag/drop integration
- `repetitions.py` — foundation for the next feature

The new configuration loader also reads the legacy `MXLIFFStatsCompanion` settings/history files as a fallback, preserving existing user preferences after the application rename.
