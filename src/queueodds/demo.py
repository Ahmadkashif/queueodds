"""Show the recorded test results and score made-up projects, offline."""

import json
from pathlib import Path

from .features import vector
from .model import DATA, load
from .odds import outlook

# Not a real project. The page starts from it.
MADE_UP = {"mw": 150.0, "technology": "solar", "process": "cluster", "lead": 5.0, "kv": 230.0, "utility": "PGAE"}
CROWD = [5.0, 0.0, 0.7, 0.5, 0.05]  # neighbours: about 150 MW waiting, none built, one withdrawn, half its group gone


def run(out="demo/index.html"):
    r = json.loads((DATA / "results.json").read_text())
    models = load()
    data = {"r": r, "m": models, "crowd": CROWD, "start": MADE_UP}
    page = (DATA / "page.html").read_text().replace("/*DATA*/null", json.dumps(data).replace("</", "<\\/"))
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page)
    return summary(r, models)


def summary(r, models):
    n = sum(t["waiting"] for t in r["tests"])
    lines = [
        "Recorded results of the held-out tests (not recomputed here).",
        f"Two test dates, {n} waiting projects, outcomes over the next five years.", "",
        f"{'forecast':<20}{'AUC built':>11}{'Brier built':>13}{'AUC withdrawn':>15}{'Brier withdrawn':>17}",
    ]  # fmt: skip
    for way in ("model", "waiting time only"):
        a, b = r["operating"]["ways"][way], r["withdrawn"]["ways"][way]
        name = "queueodds" if way == "model" else way
        lines.append(f"{name:<20}{a['auc']:>11.3f}{a['brier']:>13.4f}{b['auc']:>15.3f}{b['brier']:>17.4f}")
    lines.append("")
    for age in (0, 3, 8):
        built, gone, _ = outlook(models, MADE_UP, age, CROWD, 5)[-1]
        lines.append(f"Scored now: a made-up 150 MW solar farm after {age} years: {built:.0%} built, {gone:.0%} withdrawn.")
    return "\n".join(lines)
