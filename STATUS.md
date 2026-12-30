# Status

**State:** done (2026-12-30)

**Tests:** `24 passed, 1 skipped in 7.12s` (`uv run pytest -q`, from a clean copy without the queue report)

**Demo:** `uv run queueodds demo` (under 1 s, offline, shows recorded results)

| Criterion | Evidence |
|---|---|
| 1. Outcomes | `test_reading_a_report`, `test_names_for_the_same_place_match`, `test_study_process` |
| 2. Honest timing | `test_a_snapshot_does_not_see_later_events`, `test_training_uses_only_years_that_have_finished` |
| 3. Two competing risks | `test_three_outcomes_always_add_up_to_one`, `test_two_large_yearly_risks_are_scaled_to_fit` |
| 4. Held-out test | `test_published_results_repeat_on_the_real_file` (needs the report), `test_training_finds_a_planted_signal`, `test_recorded_results_admit_the_gain_is_unproven` |
| 5. Ranking command | `test_rank_command`, `test_bad_arguments_are_explained`, `test_wrong_files_are_explained`, `test_wrong_workbook_is_refused` |
| 6. Demo | `test_demo_is_self_contained_and_labelled`, `test_no_queue_records_are_shipped` |

## Known gaps
- The model does not clearly rank projects better than waiting time alone.
- Withdrawals were overestimated on the test dates (54% expected, 36% real).
- The report holds today's project details, not the details at each past date.
- One test is skipped unless `QUEUE_REPORT` points at the 2026-12-30 report. It passed on 2026-12-30.
