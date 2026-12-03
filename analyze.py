"""Reconcile completeness and compare freeze–thaw proxy definitions."""
import csv
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).parent


def numeric(value):
    return float(value) if value else None


def build(root=ROOT):
    source = root / "data" / "daily.csv"
    metadata = json.loads((root / "data" / "manifest.json").read_text())
    if sha256(source.read_bytes()).hexdigest() != metadata["csv_sha256"]:
        raise ValueError("The daily snapshot checksum does not match data/manifest.json")
    with source.open(newline="", encoding="utf-8") as raw:
        records = list(csv.DictReader(raw))
    if len(records) != metadata["rows"]:
        raise ValueError("The daily snapshot row count does not match its manifest")
    calendar = []
    for winter in range(2019, 2027):
        day, end = date(winter - 1, 11, 1), date(winter, 3, 31)
        while day <= end:
            calendar.append((day.isoformat(), winter))
            day += timedelta(days=1)
    with sqlite3.connect(":memory:") as db:
        db.row_factory = sqlite3.Row
        db.executescript("""
          CREATE TABLE calendar(day TEXT PRIMARY KEY, winter INTEGER NOT NULL);
          CREATE TABLE stations(station TEXT PRIMARY KEY);
          CREATE TABLE observations(station TEXT, day TEXT, low REAL, high REAL, low_flag TEXT, high_flag TEXT,
                                    PRIMARY KEY(station, day));
        """)
        db.executemany("INSERT INTO calendar VALUES (?,?)", calendar)
        db.executemany("INSERT INTO stations VALUES (?)", [(s,) for s in sorted(metadata["station_names"])])
        db.executemany("INSERT INTO observations VALUES (?,?,?,?,?,?)",
                       [(r["station"], r["date"], numeric(r["low"]), numeric(r["high"]), r["low_flag"], r["high_flag"]) for r in records])
        rows = [dict(row) for row in db.execute((root / "analyze.sql").read_text())]
    return {"stations": metadata["station_names"], "source_rows": len(records), "windows": rows}


def write(root=ROOT):
    report = build(root)
    destination = root / "site"
    destination.mkdir(exist_ok=True)
    (destination / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    with (destination / "windows.csv").open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(report["windows"][0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(report["windows"])
    html = (root / "dashboard.html").read_text()
    (destination / "index.html").write_text(html.replace("__REPORT__", json.dumps(report, separators=(",", ":"))))
    return report


if __name__ == "__main__":
    result = write()
    rows = [r for r in result["windows"] if r["width"] == 0]
    for key in ("expected", "paired_known", "paired_airport", "paired_coastal", "paired_disagree"):
        print(key, sum(r[key] for r in rows))
