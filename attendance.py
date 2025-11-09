import os
import csv
from datetime import datetime

HEADER_V2 = ["name", "time", "distance", "session"]  # v2 adds 'session'

def _csv_path(att_dir: str) -> str:
    os.makedirs(att_dir, exist_ok=True)
    date_str = datetime.now().strftime("%Y-%m-%d")
    return os.path.join(att_dir, f"Attendance-{date_str}.csv")

def _load_rows(path: str):
    rows = []
    if os.path.exists(path):
        with open(path, "r", newline="", encoding="utf-8") as f:
            rows = list(csv.reader(f))
    return rows

def _ensure_header(rows):
    if not rows:
        return [HEADER_V2]
    header = rows[0]
    # Upgrade old files without 'session' column
    if header == ["name", "time", "distance"]:
        rows[0] = HEADER_V2
        for i in range(1, len(rows)):
            if len(rows[i]) == 3:
                rows[i].append("")  # backfill blank session
    elif header != HEADER_V2:
        # Unknown shape → enforce V2 header
        rows.insert(0, HEADER_V2)
    return rows

def mark_attendance(att_dir: str, name: str, distance: float,
                    allow_duplicates: bool = False,
                    session_id: str = "-", dedupe_scope: str = "session"):
    """
    dedupe_scope:
      - 'day'     : one entry per person per day (legacy)
      - 'session' : one entry per person per run (default)
    """
    path = _csv_path(att_dir)
    rows = _load_rows(path)
    rows = _ensure_header(rows)

    if not allow_duplicates:
        if dedupe_scope == "day":
            for r in rows[1:]:
                if r[0] == name:
                    return path
        elif dedupe_scope == "session":
            for r in rows[1:]:
                if len(r) >= 4 and r[0] == name and r[3] == session_id:
                    return path

    # 12-hour format with AM/PM
    now = datetime.now().strftime("%I:%M:%S %p")
    new_row = [name, now, f"{distance:.4f}", session_id]
    rows.append(new_row)

    with open(path, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)
    return path
