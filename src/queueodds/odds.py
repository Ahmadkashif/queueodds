"""Two yearly risks, being built and being withdrawn, rolled forward."""

from .features import vector
from .model import score


def yearly(models, x):
    """(chance of starting operation, chance of withdrawing) in the next year."""
    built, gone = score(models["built"], x)[0], score(models["withdrawn"], x)[0]
    total = built + gone
    return (built / total, gone / total) if total > 1 else (built, gone)


def outlook(models, p, age, crowd, years=10):
    """[(built, withdrawn, still waiting)] after 1..years. Facts about neighbours stay
    as they are today, because their future is unknown."""
    built = gone = 0.0
    left, out = 1.0, []
    for k in range(years):
        b, g = yearly(models, vector(p, age + k, crowd))
        built, gone, left = built + left * b, gone + left * g, left * (1 - b - g)
        out.append((built, gone, left))
    return out
