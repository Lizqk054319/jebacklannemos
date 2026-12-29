from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable, Mapping, Any

HISTORY_CSV_FIELDS = (
    "time",
    "item",
    "price",
    "seller",
    "enchants",
    "repairs",
    "expires",
    "name_color",
    "raw_text",
)


def history_query_matches(query: str, values: Iterable[object]) -> bool:
    needle = (query or "").strip().casefold()
    if not needle:
        return True
    haystack = " ".join(str(value) for value in values if value is not None).casefold()
    return needle in haystack


def write_history_csv(path: str | Path, records: Iterable[Mapping[str, Any]]) -> int:
    rows = list(records)
    with Path(path).open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=HISTORY_CSV_FIELDS, extrasaction="ignore")
        writer.writeheader()
        for record in rows:
            row = dict(record)
            enchants = row.get("enchants") or []
            row["enchants"] = ", ".join(str(value) for value in enchants)
            writer.writerow(row)
    return len(rows)
