"""Everything here is invented: small workbooks in the real queue report layout."""

import datetime as dt
import random

import openpyxl

from queueodds.queue import END, SHEETS

COLUMNS = ["Project Name", "Queue Position", "Queue Date", "Application Status", "Study\nProcess", "Fuel-1", "Fuel-2",
           "Net MWs to Grid", "Utility", "Station or Transmission Line",
           "Proposed\nOn-line Date\n(as filed with IR)", "Current\nOn-line Date"]  # fmt: skip


def project(key, status, start, end=None, **over):
    at = lambda d: d and dt.datetime.combine(d, dt.time(8))  # noqa: E731
    return {"status": status, "Project Name": "MADE UP", "Queue Position": key, "Queue Date": at(start),
            "Study\nProcess": "C07", "Fuel-1": "Solar", "Net MWs to Grid": 100, "Utility": "PGAE",
            "Station or Transmission Line": "Alpha Substation 230 kV",
            "Proposed\nOn-line Date\n(as filed with IR)": at(start.replace(year=start.year + 4)), "end": at(end)} | over  # fmt: skip


def workbook(path, projects, report="12/30/2026"):
    book = openpyxl.Workbook()
    book.remove(book.active)
    for title, status in SHEETS.items():
        sheet = book.create_sheet(title)
        sheet.append([f"Report Run Date: {report}"])
        sheet.append(["Generating Facility"])
        head = COLUMNS + ([END[status].replace(" ", "\n", 1)] if status in END else [])
        sheet.append(head)
        for p in projects:
            if p["status"] == status:
                sheet.append([p.get(c) for c in COLUMNS] + ([p["end"]] if status in END else []))
        sheet.append(["Total", None])
    book.save(path)
    return str(path)


def invented_queue(n=900, seed=5):
    """Wind projects are usually built after about four years. Solar projects usually withdraw."""
    rng, out = random.Random(seed), []
    for i in range(n):
        start = dt.date(2005, 1, 1) + dt.timedelta(days=rng.randrange(7600))
        wind = rng.random() < 0.4
        built = rng.random() < (0.85 if wind else 0.1)
        end = start + dt.timedelta(days=int(rng.uniform(900, 2200) if built else rng.uniform(200, 1800)))
        status = "active" if end > dt.date(2026, 12, 30) else "operating" if built else "withdrawn"
        out.append(project(str(i), status, start, None if status == "active" else end,
                           **{"Fuel-1": "Wind Turbine" if wind else "Solar",
                              "Station or Transmission Line": f"{chr(65 + i % 26)}lpha Substation 115 kV"}))  # fmt: skip
    return out
