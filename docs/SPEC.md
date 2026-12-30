# Spec: queueodds

## User
Someone who has to put a number on a waiting grid connection request: a developer choosing which positions to keep, a lender, or a buyer of early-stage projects.

## Acceptance criteria
1. **Outcomes.** Each request in the California ISO queue report is operating, withdrawn or still waiting. Requests whose end date is missing or impossible are left out and counted.
2. **Honest timing.** A forecast made on a date uses only events up to that date. Training uses only years that had already finished by then.
3. **Two competing risks.** Built, withdrawn and still waiting always add up to 100%, for every year ahead.
4. **Held-out test.** Settings are tuned on early dates. The test uses two later dates whose five-year outcomes do not overlap, against waiting time alone, with 95% intervals.
5. **Ranking command.** `queueodds rank` reads the public report and gives a CSV of waiting projects with both chances and the main reasons. Bad input gives a clear message and a non-zero exit code.
6. **Demo.** `queueodds demo` works offline in under 60 seconds and writes one self-contained page. It shows recorded results and scores made-up projects only.

## Out of scope
- Grid operators other than the California ISO.
- Study costs, land, permits, power contracts and finance.
- The date a project will start, or its value.
