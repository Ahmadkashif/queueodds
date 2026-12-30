"""What could be known about a waiting project on a given day."""

import math

NAMES = [
    "years waiting", "years waiting, squared", "first year in the queue", "size", "solar", "wind", "gas", "battery only",
    "studied in a cluster", "small-project process", "lead time asked for", "past the date asked for",
    "connection voltage", "PG&E area", "SCE area", "SDG&E area", "size waiting at the same station",
    "built before at the same station", "withdrawn before at the same station", "share of its study group withdrawn",
    "share of its study group built",
]  # fmt: skip


def waiting(p, day):
    return p["start"] <= day and (p["end"] is None or p["end"] > day)


def ended(p, day, status):
    return p["status"] == status and p["end"] <= day


class Snapshot:
    """The queue as it stood on one day. Nothing after that day is used."""

    def __init__(self, projects, day):
        self.day, self.stations, self.groups = day, {}, {}
        seen = [p for p in projects if p["start"] <= day]
        self.waiting = [p for p in seen if waiting(p, day)]
        for p in seen:
            s = self.stations.setdefault(p["station"], [0.0, 0, 0])
            g = self.groups.setdefault(p["group"], [0, 0, 0])
            g[0] += 1
            if waiting(p, day):
                s[0] += p["mw"]
            elif ended(p, day, "operating"):
                s[1] += 1
                g[1] += 1
            else:
                s[2] += 1
                g[2] += 1

    def crowd(self, p):
        """Facts that depend on the other projects."""
        mw, built, gone = self.stations[p["station"]] if p["station"] else (p["mw"], 0, 0)
        n, g_built, g_gone = self.groups[p["group"]]
        return [math.log1p(max(0.0, mw - p["mw"])), math.log1p(built), math.log1p(gone), g_gone / n, g_built / n]

    def features(self, p):
        return vector(p, (self.day - p["start"]).days / 365.25, self.crowd(p))


def vector(p, age, crowd):
    lead = None if p["lead"] is None else max(0.0, min(15.0, p["lead"]))
    return [
        age, age * age, float(age < 1), math.log1p(p["mw"]),
        *(float(p["technology"] == t) for t in ("solar", "wind", "gas", "battery")),
        float(p["process"] == "cluster"), float(p["process"] == "fast"), lead,
        None if lead is None else float(age > lead),
        None if p["kv"] is None else math.log(p["kv"]),
        *(float(p["utility"] == u) for u in ("PGAE", "SCE", "SDGE")), *crowd,
    ]  # fmt: skip
