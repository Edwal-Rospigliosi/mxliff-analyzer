# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 Edwal Rospigliosi

"""CSV and Excel report generation, independent of file dialogs."""

import csv
from pathlib import Path

from .models import FileStatistics


def export_rows(results: list[FileStatistics]) -> list[dict]:
    rows = []
    for result in results:
        rows.append({
            "File": result.file,
            "Total segments": result.total_segments,
            "Locked segments": result.locked_segments,
            "Unlocked segments": result.unlocked_segments,
            "Confirmed segments": result.confirmed_segments,
            "Partial segments": result.partial_segments,
            "Remaining segments": result.remaining_segments,
            "Unlocked words": result.unlocked_words,
            "Confirmed words": result.confirmed_words,
            "Partial words": result.partial_words,
            "Remaining words": result.remaining_words,
            "Progress %": round(result.progress_percent, 1),
        })
    return rows


def export_csv(path: str | Path, results: list[FileStatistics]) -> None:
    rows = export_rows(results)
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def export_xlsx(path: str | Path, results: list[FileStatistics], summary: FileStatistics) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Font

    rows = export_rows(results)
    if not rows:
        return

    wb = Workbook()
    ws = wb.active
    ws.title = "Files"
    headers = list(rows[0].keys())
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True)
    for row in rows:
        ws.append([row[h] for h in headers])

    ws2 = wb.create_sheet("TM breakdown")
    ws2.append([
        "Category",
        "Unlocked segments",
        "Unlocked words",
        "Remaining segments",
        "Remaining words",
    ])
    for cell in ws2[1]:
        cell.font = Font(bold=True)
    for category, bucket in summary.buckets.items():
        ws2.append([
            category,
            bucket.segments,
            bucket.words,
            bucket.remaining_segments,
            bucket.remaining_words,
        ])

    wb.save(path)


def repetition_rows(groups) -> list[dict]:
    """Convert repetition groups to flat export rows."""
    rows = []
    for group in groups:
        rows.append({
            "Source": group.source,
            "Occurrences": group.count,
            "Repeated occurrences": group.repeated_occurrences,
            "Words per segment": group.words_per_segment,
            "Repeated words": group.repeated_words,
            "Distinct translations": group.translation_count,
            "Consistency": "Inconsistent" if group.inconsistent else "Consistent",
        })
    return rows


def export_repetitions_csv(path: str | Path, groups) -> None:
    rows = repetition_rows(groups)
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def export_repetitions_xlsx(path: str | Path, groups) -> None:
    """Export repetition summary and every occurrence to an Excel workbook."""
    from openpyxl import Workbook
    from openpyxl.styles import Font

    rows = repetition_rows(groups)
    wb = Workbook()
    ws = wb.active
    ws.title = "Repetitions"

    if rows:
        headers = list(rows[0].keys())
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for row in rows:
            ws.append([row[h] for h in headers])

    detail = wb.create_sheet("Occurrences")
    detail_headers = ["Source", "File", "Segment ID", "Target", "Locked"]
    detail.append(detail_headers)
    for cell in detail[1]:
        cell.font = Font(bold=True)
    for group in groups:
        for occurrence in group.occurrences:
            detail.append([
                group.source,
                occurrence.file,
                occurrence.segment_id,
                occurrence.target,
                "Yes" if occurrence.locked else "No",
            ])

    wb.save(path)
