"""Scores for forecast chances. Plain Python."""

import random


def order(scores):
    return sorted(range(len(scores)), key=lambda i: (-scores[i], i))


def found(scores, labels, budget):
    """(outcomes inside the top `budget` share, size of that list)."""
    n = max(1, round(len(scores) * budget))
    return sum(labels[i] for i in order(scores)[:n]), n


def auc(scores, labels):
    """Chance that a project with the outcome ranks above one without it. Ties count half."""
    ranked = sorted(range(len(scores)), key=lambda i: scores[i])
    total, i = 0.0, 0
    while i < len(ranked):
        j = i
        while j < len(ranked) and scores[ranked[j]] == scores[ranked[i]]:
            j += 1
        total += (i + j + 1) / 2 * sum(labels[ranked[k]] for k in range(i, j))
        i = j
    good = sum(labels)
    return (total - good * (good + 1) / 2) / (good * (len(labels) - good))


def average_precision(scores, labels):
    """Area under the precision-recall curve. Ties are scored as one group."""
    ranked = order(scores)
    hits = seen = i = 0
    area, good = 0.0, sum(labels)
    while i < len(ranked):
        j, new = i, 0
        while j < len(ranked) and scores[ranked[j]] == scores[ranked[i]]:
            new += labels[ranked[j]]
            j += 1
        hits, seen = hits + new, j
        area += new / good * hits / seen
        i = j
    return area


def brier(chances, labels):
    return sum((p - y) ** 2 for p, y in zip(chances, labels, strict=True)) / len(labels)


def calibration(chances, labels, bands=5):
    """[mean chance, observed share, projects] in equal bands, lowest first."""
    ranked = order(chances)[::-1]
    out = []
    for b in range(bands):
        part = ranked[len(ranked) * b // bands : len(ranked) * (b + 1) // bands]
        n = len(part)
        out.append([sum(chances[i] for i in part) / n, sum(labels[i] for i in part) / n, n])
    return out


def interval(measure, pools, rounds=500, seed=7):
    """95% interval of measure(a) - measure(b), averaged over test years.

    `pools` is a list of (labels, a, b), one per test year. Projects are resampled.
    """
    rng, gaps = random.Random(seed), []
    for _ in range(rounds):
        gap = 0.0
        for y, a, b in pools:
            while True:
                pick = rng.choices(range(len(y)), k=len(y))
                labels = [y[i] for i in pick]
                if 0 < sum(labels) < len(labels):
                    break
            gap += measure([a[i] for i in pick], labels) - measure([b[i] for i in pick], labels)
        gaps.append(gap / len(pools))
    gaps.sort()
    return [gaps[int(0.025 * rounds)], gaps[int(0.975 * rounds)]]
