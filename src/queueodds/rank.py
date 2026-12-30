"""Score every project still waiting in a queue report."""

import csv

from .features import NAMES, Snapshot
from .model import load, score
from .train import forecast


def rank(projects, day, utility=None, top=None, years=5):
    models = load()
    snap = Snapshot(projects, day)
    rows = []
    for p, built, gone in forecast(models, projects, day, years):
        if utility and p["utility"].upper() != utility.upper():
            continue
        _, pushes = score(models["built"], snap.features(p))
        best = sorted(zip(pushes, NAMES, strict=True), key=lambda t: -abs(t[0]))[:3]
        rows.append({"queue": p["id"], "place": p["place"], "utility": p["utility"], "technology": p["technology"],
                     "mw": p["mw"], "years": (day - p["start"]).days / 365.25, "built": built, "withdrawn": gone,
                     "why": [f"{'+' if v > 0 else '-'} {n}" for v, n in best]})  # fmt: skip
    if not rows:
        raise ValueError(f"no waiting projects for utility {utility!r}" if utility else "no waiting projects")
    rows.sort(key=lambda r: (-r["built"], r["queue"]))
    return rows[:top]


def write(rows, handle):
    w = csv.writer(handle)
    w.writerow(["queue position", "connection point", "utility", "technology", "MW", "years waiting",
                "built in 5 years", "withdrawn in 5 years", "main reasons"])  # fmt: skip
    for r in rows:
        w.writerow([r["queue"], r["place"], r["utility"], r["technology"], f"{r['mw']:g}", f"{r['years']:.1f}",
                    f"{r['built']:.3f}", f"{r['withdrawn']:.3f}", "; ".join(r["why"])])  # fmt: skip
