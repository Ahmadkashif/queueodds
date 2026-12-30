"""Tune on early dates, test on later ones, then fit the model that ships."""

import datetime as dt
import json
from pathlib import Path

from . import metrics
from .features import NAMES, Snapshot
from .model import DATA, fit
from .odds import outlook
from .queue import read

ALPHAS = [100, 300, 1000]
FIRST = 2008  # withdrawal dates are mostly missing before 2007
YEARS = 5
TUNE = [dt.date(2011, 1, 1), dt.date(2012, 1, 1), dt.date(2013, 1, 1)]
TEST = [dt.date(2016, 1, 1), dt.date(2021, 1, 1)]  # their five-year outcomes do not overlap
WAIT_ONLY = {"years waiting", "years waiting, squared", "first year in the queue"}


def later(day, years):
    return day.replace(year=day.year + years)


def person_years(projects, until):
    """One row per waiting project per half-year, with what happened in the next year.
    Only years that had finished by `until` are used."""
    rows, year = [], FIRST
    while True:
        for month in (1, 7):
            day = dt.date(year, month, 1)
            end = later(day, 1)
            if end > until:
                return rows
            snap = Snapshot(projects, day)
            for p in snap.waiting:
                status = p["status"] if p["end"] and p["end"] <= end else None
                rows.append((snap.features(p), int(status == "operating"), int(status == "withdrawn")))
        year += 1


def fit_both(rows, alpha, only=None):
    """`only` blanks every other input, which gives the waiting-time baseline."""
    x = [[v if only is None or n in only else None for v, n in zip(r[0], NAMES, strict=True)] for r in rows]
    return {"built": fit(x, [r[1] for r in rows], alpha), "withdrawn": fit(x, [r[2] for r in rows], alpha)}


def forecast(models, projects, day, years=YEARS):
    snap = Snapshot(projects, day)
    out = []
    for p in snap.waiting:
        end = outlook(models, p, (day - p["start"]).days / 365.25, snap.crowd(p), years)[-1]
        out.append((p, end[0], end[1]))
    return out


def outcome(p, day, status):
    return int(p["status"] == status and p["end"] <= later(day, YEARS))


def evaluate(projects, day, alpha):
    rows = person_years(projects, day)
    ways = {"model": fit_both(rows, alpha), "waiting time only": fit_both(rows, alpha, WAIT_ONLY)}
    got = {w: forecast(m, projects, day) for w, m in ways.items()}
    waiting = [p for p, _, _ in got["model"]]
    return {
        "day": day, "waiting": len(waiting), "train_rows": len(rows),
        "real": {s: [outcome(p, day, s) for p in waiting] for s in ("operating", "withdrawn")},
        "chance": {w: {"operating": [b for _, b, _ in g], "withdrawn": [x for _, _, x in g]} for w, g in got.items()},
        "smallest": [-p["mw"] for p in waiting],
    }  # fmt: skip


def pooled(tests, way, status):
    pairs = [(t["chance"][way][status], t["real"][status]) for t in tests]
    p = [v for a, _ in pairs for v in a]
    y = [v for _, b in pairs for v in b]
    return {
        "auc": sum(metrics.auc(a, b) for a, b in pairs) / len(pairs),
        "auc_by_test": [metrics.auc(a, b) for a, b in pairs],
        "brier": metrics.brier(p, y), "mean_chance": sum(p) / len(p), "real_share": sum(y) / len(y),
    }  # fmt: skip


def report(tests):
    out = {}
    for status in ("operating", "withdrawn"):
        real = [v for t in tests for v in t["real"][status]]
        model = [v for t in tests for v in t["chance"]["model"][status]]
        pools = [(t["real"][status], t["chance"]["model"][status], t["chance"]["waiting time only"][status]) for t in tests]
        out[status] = {
            "ways": {w: pooled(tests, w, status) for w in ("model", "waiting time only")},
            "auc_gain_95": metrics.interval(metrics.auc, pools),
            "brier_gain_95": [-v for v in metrics.interval(metrics.brier, pools)][::-1],
            "brier_best_constant": sum(real) / len(real) * (1 - sum(real) / len(real)),
            "calibration": metrics.calibration(model, real),
        }  # fmt: skip
    out["auc_smallest_first"] = sum(metrics.auc(t["smallest"], t["real"]["operating"]) for t in tests) / len(tests)
    return out


def run(path, out=DATA):
    projects, day, dropped = read(path)
    tuning = {}
    for alpha in ALPHAS:
        tests = [evaluate(projects, d, alpha) for d in TUNE]
        tuning[alpha] = sum(pooled(tests, "model", s)["brier"] for s in ("operating", "withdrawn")) / 2
    alpha = min(tuning, key=tuning.get)
    tests = [evaluate(projects, d, alpha) for d in TEST]
    rows = person_years(projects, day)
    models = fit_both(rows, alpha) | {"names": NAMES, "report_date": day.isoformat()}
    now = forecast(models, projects, day)
    status = [p["status"] for p in projects]
    result = {
        "report_date": day.isoformat(), "requests": {s: status.count(s) for s in ("active", "operating", "withdrawn")},
        "left_out_for_missing_dates": dropped, "alpha": alpha, "tuning_brier": tuning, "years": YEARS,
        "tests": [{"day": t["day"].isoformat(), "waiting": t["waiting"], "train_rows": t["train_rows"],
                   **{s: sum(t["real"][s]) for s in t["real"]}} for t in tests],
        **report(tests), "final_rows": len(rows),
        "now": {"waiting": len(now), "mean_built": sum(b for _, b, _ in now) / len(now),
                "mean_withdrawn": sum(g for _, _, g in now) / len(now)},
    }  # fmt: skip
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "model.json").write_text(json.dumps(models, indent=1) + "\n")
    (out / "results.json").write_text(json.dumps(result, indent=1) + "\n")
    return result
