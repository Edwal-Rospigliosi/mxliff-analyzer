# MXLIFF Toolkit

Open-source desktop toolkit for translators and localization professionals working with Phrase/Memsource MXLIFF files.

## Current features

- Analyze one or more `.mxliff` files or a whole folder.
- Count total, locked, unlocked, confirmed, partial and remaining segments.
- Count unlocked workload words.
- Break down TM/match categories.
- Estimate remaining time from a words-per-hour rate.
- Export CSV and Excel statistics.
- Save workload snapshots and compare progress over time.
- **Repetition Explorer** across one file or an entire batch/project:
  - exact internal repetitions;
  - optional case-insensitive matching;
  - optional punctuation-insensitive matching;
  - optional inclusion/exclusion of locked segments;
  - configurable minimum occurrence count;
  - filter to show only source repetitions with inconsistent target translations;
  - occurrence detail by file and segment ID;
  - repeated-word estimate;
  - CSV and Excel repetition reports.
- Optional drag-and-drop support through `tkinterdnd2`.
- About dialog with author, website, GitHub and GPL information.

## Run from source

```powershell
python launcher.py
```

Install optional dependencies with:

```powershell
pip install -r requirements.txt
```

Run the automated tests with:

```powershell
python -m pytest -q
```

## Repetition Explorer

Open one or more MXLIFF files, then select the **Repetitions** tab. The table groups repeated source segments and shows the number of occurrences, number of distinct non-empty translations, consistency status and estimated repeated words. Select or double-click a row to see every occurrence and its target translation.

The consistency flag is intentionally simple and transparent: if the same repeated source text has more than one distinct non-empty target text, the group is marked **Inconsistent**. This is a review aid, not an automatic error verdict; context may justify different translations.

## Architecture

The application uses a `src/` package layout. Parsing, statistics, GUI, exporting, repetition analysis, history and configuration are separated into independent modules so future QA and project-comparison features can be added without growing a single monolithic script.

## Author

Edwal Rospigliosi  
https://edwalrospigliosi.com

## License

GNU General Public License v3.0 or later. See `LICENSE`.
