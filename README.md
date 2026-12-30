# queueodds

Most power projects that ask to join the grid are withdrawn, but a waiting project's place in the queue does not say how likely it is to be built. This tool gives each project waiting in the California ISO queue a chance of being built, and of being withdrawn, over the next five years.

![The demo page: a made-up project and its odds over five years](demo/screenshot.png)

## Quick start

```sh
uv run queueodds demo                                         # offline: recorded results and a what-if page in demo/index.html
uv run queueodds rank --queue publicqueuereport.xlsx --top 25
uv run queueodds rank --queue publicqueuereport.xlsx --utility SCE
```

`rank` needs the queue report (385 KB) from https://www.caiso.com/documents/publicqueuereport.xlsx. No copy is in this repo.

## How it works

1. Read every request in the report: waiting, operating or withdrawn.
2. Rebuild the queue as it stood every half-year since 2008, using only events up to that day.
3. Two logistic models learn the yearly chance of starting operation and of withdrawing. This is survival analysis with two competing outcomes.
4. Roll the two chances forward year by year. Built, withdrawn and still waiting always add up to 100%.

The inputs are waiting time, size, technology, study process, connection voltage, utility area, and what has happened to other projects at the same station and in the same study group.

## Measured results

Forecasts made for 1 January 2016 and 1 January 2021 and checked five years later: 621 waiting projects, 119 built, 221 withdrawn. Each used only what was known by its date. Settings were tuned on 2011 to 2013.

| Forecast | AUC, built | Brier, built | AUC, withdrawn | Brier, withdrawn |
|---|---|---|---|---|
| **queueodds** | 0.744 | 0.1511 | 0.737 | 0.2277 |
| Waiting time only | 0.733 | 0.1542 | 0.730 | 0.2414 |
| Same chance for all, set with hindsight | 0.500 | 0.1549 | 0.500 | 0.2292 |

- **Waiting time says almost as much as everything else.** The AUC gain for "built" has a 95% interval of -0.009 to 0.032, so it is not proven. The gain for "withdrawn" is not proven either (-0.009 to 0.024).
- **The one clear gain** is a smaller error in the withdrawal chances (Brier gain 0.005 to 0.018).
- **Use the order more than the exact chances.** The model expected 54% to withdraw and 36% did. For "built" it expected 17% and 19% were.
- **The top of the list is too optimistic.** The highest fifth was given 39% and 27% were built. The next fifth was given 21% and 44% were built.

The shipped model is fitted on 12,624 half-yearly records of 2,220 requests, up to 30 December 2026.

## Limits

- California only. Other grid operators have different rules and results.
- The report shows each project as it is today. Size, technology or connection point may have been changed since the request, and older values are not published. This can make the test look better than a real forecast.
- The study costs that developers see are not in the report. They may matter more than anything used here.
- 58 finished requests have a missing or impossible end date and are left out. Most joined the queue before 2006.
- Withdrawals come in waves: 180 are dated 2008 and 37 are dated 2009. The model does not know what causes a wave.
- The same project appears in many half-years, and the intervals treat projects as independent. Projects in one study group are not, so the true uncertainty is wider.
- This is not financial or legal advice.

## Repeat the training

```sh
uv run --extra train queueodds train --queue publicqueuereport.xlsx    # a few seconds
```

The report is replaced often, so a new copy will give slightly different numbers.

## Data

California ISO, public queue report. See [DATA_LICENSES.md](DATA_LICENSES.md). Code: MIT.
