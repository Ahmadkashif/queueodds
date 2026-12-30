"""Read the California ISO public queue report into plain records."""

import datetime as dt
import re
from pathlib import Path

SHEETS = {"Grid GenerationQueue": "active", "Completed Generation Projects": "operating",
          "Withdrawn Generation Projects": "withdrawn"}  # fmt: skip
NEEDED = ["Queue Position", "Queue Date", "Study Process", "Fuel-1", "Net MWs to Grid", "Utility",
          "Station or Transmission Line", "Proposed On-line Date (as filed with IR)"]  # fmt: skip
END = {"operating": "Actual On-line Date", "withdrawn": "Withdrawn Date"}


def day(value):
    if isinstance(value, dt.datetime):
        return value.date()
    return value if isinstance(value, dt.date) else None


def technology(fuels):
    """Main technology. A battery beside a generator is ignored: batteries were often
    added years later to projects that survived, so counting them would leak the outcome."""
    fuels = [f.lower() for f in fuels if f]
    for word, name in (("solar", "solar"), ("wind", "wind"), ("natural gas", "gas")):
        if any(word in f for f in fuels):
            return name
    return "battery" if fuels and all("battery" in f for f in fuels) else "other"


def station(text):
    """A comparable name for the connection point: 'Devers Substation 230kV Bus' -> 'devers'."""
    t = re.sub(r"\d+(\.\d+)?\s*kv", " ", str(text or "").lower())
    t = re.sub(r"\b(sub|substations?|switchyard|switching|station|bus|line|lines|tap|the|at|on|new|kv|no)\b", " ", t)
    return " ".join(re.findall(r"[a-z]+", t))


def voltage(text):
    found = [float(v) for v in re.findall(r"(\d+(?:\.\d+)?)\s*kv", str(text or "").lower())]
    return max(found) if found else None


def process(name):
    """Serial: one at a time. Cluster: studied in yearly groups. Fast: small projects."""
    name = str(name or "").strip().upper()
    if re.fullmatch(r"C\d+", name) or name == "TC":
        return "cluster"
    return "fast" if name.startswith(("SGIP", "ISP", "FT")) else "serial"


def read(path):
    """(records, report date, counts of records left out)."""
    import openpyxl

    book = openpyxl.load_workbook(Path(path), read_only=True, data_only=True)
    records, dropped, report = [], {"operating": 0, "withdrawn": 0}, None
    for title, status in SHEETS.items():
        if title not in book.sheetnames:
            raise ValueError(f"not a California ISO queue report: no sheet called {title!r}")
        rows = list(book[title].iter_rows(values_only=True))
        top = next((i for i, r in enumerate(rows) if "Queue Position" in r), None)
        if top is None:
            raise ValueError(f"sheet {title!r} has no 'Queue Position' column")
        head = [re.sub(r"\s+", " ", str(c)).strip() if c else "" for c in rows[top]]
        missing = [n for n in [*NEEDED, *([END[status]] if status in END else [])] if n not in head]
        if missing:
            raise ValueError(f"sheet {title!r} lacks {', '.join(missing)}")
        for r in rows[:top]:
            for cell in r:
                if m := re.search(r"Run Date:\s*(\d+)/(\d+)/(\d+)", str(cell or "")):
                    report = dt.date(int(m[3]), int(m[1]), int(m[2]))
        for r in rows[top + 1 :]:
            row = dict(zip(head, r, strict=False))
            start = day(row["Queue Date"])
            if row["Queue Position"] is None or start is None:
                continue
            end = day(row[END[status]]) if status in END else None
            if status in END and (end is None or end <= start):
                dropped[status] += 1
                continue
            asked = day(row["Proposed On-line Date (as filed with IR)"])
            place = row["Station or Transmission Line"]
            records.append({
                "id": str(row["Queue Position"]).strip(), "status": status, "start": start, "end": end,
                "process": process(row["Study Process"]), "group": str(row["Study Process"] or "").strip(),
                "technology": technology([row.get(f"Fuel-{i}") for i in (1, 2, 3)]),
                "mw": float(row["Net MWs to Grid"] or 0), "utility": str(row["Utility"] or "").strip(),
                "place": str(place or "").strip(), "station": station(place), "kv": voltage(place),
                "lead": (asked - start).days / 365.25 if asked else None,
            })  # fmt: skip
    if report is None:
        raise ValueError("the report has no run date")
    return records, report, dropped
