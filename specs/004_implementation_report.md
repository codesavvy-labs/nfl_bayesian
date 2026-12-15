# Specification 004 implementation report

The 2016–2025 regular seasons passed all 16 acceptance criteria on
`feature/historical-schedule-support`. The season rows sum to
5 × 256 + 4 × 272 + 271 = **2,639 games** and **5,278 team records**.
Sections 4 and 19 now agree.

## Review of the restored requirements

The remainder of §14.2 and §§14.3–20 supplied the full negative test cases,
cancellation and alias tests, regression and integration requirements,
verification sequence, documentation, report, acceptance criteria and
development constraints. The existing working tree already implemented the
production requirements and most tests. The review retained that work.

| File | Change relative to the reference |
| --- | --- |
| historical_data.py | Centralized supported years, schedule limits, team exceptions and explicit cancellation handling. Extended staged generation and manifest reporting. |
| research/teams.py | Mapped historical names and codes to existing franchises. |
| test_historical_data.py | Covered both eras, cancellations, CLI and staging. Follow-up checks cover all names and codes, ambiguous input and incorrect allocation of 542 records. Synthetic dates now advance weekly. |
| historical_integration.py | Extended coverage to ten seasons. Added combined totals, manifest checks, ordered schemas, dates, scoring components and explicit Stan T assertions during review. |
| README.md | Documented commands, output, schedule rules and exclusions. |
| research/DATA_VALIDATION.md | Recorded identifiers and source findings. |
| VALIDATION.md | Preserved prior history and recorded follow-up results. |
| specs/004_historical_schedule_support.md | User-supplied complete specification, untracked. Corrected both aggregates. |
| specs/004_implementation_report.md | New report and proposed PR text. |

## Sources and reconciliation

The existing acquisition manifest records 2026-12-15 16:05:56 UTC, Python
3.12.3, nflreadpy 0.1.5 and Polars 2.2.0. The saved schedule frame had
2,761 rows and 46 columns. Weekly statistics had 5,522 rows and 138 columns.
Both used season, week and game_id. Schedules supplied game_type, gameday,
home/away teams and scores. Weekly rows supplied season_type, team,
opponent_team and the [scoring fields](../README.md#source-fields-and-checks).
All required fields were available. Only REG rows entered reconciliation.

Schedules and game IDs used SD in 2016 and OAK through 2019. Weekly teams
used LAC and LV. WAS remained stable. San Diego, Oakland and the two prior
Washington names resolve to today's franchises. Original IDs remain intact.
Neither input contained 2022_17_BUF_CIN. The manifest records its absence
and empty partial statistics. Synthetic tests exercised all four combinations
of schedule presence and partial statistics, and rejected populated scores
and mismatched participants or weeks.

No new scoring discrepancy required a change. Both representations matched
every final score. Existing 2023 blocked kicks, safeties, defensive conversion
and touchdown classification checks passed.

## Verification

The review reused the previous combined acquisition in `output/spec004`.
It replayed the two saved nflverse frames through generation in temporary
directories for 2023–24, 2016, 2020, 2021, 2022, 2025, 2017–19 and finally
all ten seasons. All season summaries and 20 SHA-256 values matched the
original run. All four 2023–24 files matched `output/historical` byte for byte.
The [acquisition command](../README.md#historical-regular-season-data-specifications-002-and-004)
can reproduce the run with current upstream data.

| Command in the project virtual environment | Final result |
| --- | --- |
| `python -m pytest -q` | 88 passed |
| `HISTORICAL_OUT=output/spec004 python -m pytest -q historical_integration.py` | 12 passed |
| `python -m pytest -q reference_regression.py` | 3 passed |
| `git diff --check` | PASS |

The first run of the new negative test replaced the Rams while expecting
Arizona. Correcting the fixture index resolved the failure without changing
production validation.

Each row passed the schedule and checksum checks. The two score columns
count exact matches. N and T come from Stan data after regular-season preparation.

| Season | Games | Records | Games per team | Canonical | Model | N | T | Result |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |
| 2016 | 256 | 512 | 16 | 512 | 512 | 256 | 32 | PASS |
| 2017 | 256 | 512 | 16 | 512 | 512 | 256 | 32 | PASS |
| 2018 | 256 | 512 | 16 | 512 | 512 | 256 | 32 | PASS |
| 2019 | 256 | 512 | 16 | 512 | 512 | 256 | 32 | PASS |
| 2020 | 256 | 512 | 16 | 512 | 512 | 256 | 32 | PASS |
| 2021 | 272 | 544 | 17 | 544 | 544 | 272 | 32 | PASS |
| 2022 | 271 | 542 | 17 except BUF/CIN 16 | 542 | 542 | 271 | 32 | PASS |
| 2023 | 272 | 544 | 17 | 544 | 544 | 272 | 32 | PASS |
| 2024 | 272 | 544 | 17 | 544 | 544 | 272 | 32 | PASS |
| 2025 | 272 | 544 | 17 | 544 | 544 | 272 | 32 | PASS |
| Total | 2,639 | 5,278 | | 5,278 | 5,278 | | | PASS |

## Acceptance criteria

| §19 | Status | Evidence |
| --- | --- | --- |
| 1 | PASS | Ten acquired seasons reproduced from saved inputs. |
| 2 | PASS | Combined manifest and CSV counts agree at 2,639 and 5,278. |
| 3 | PASS | Both eras, week limits and individual team counts verified. |
| 4 | PASS | Actual omission and synthetic cancellation cases verified. |
| 5 | PASS | Alias tests and 32 canonical identities each year. |
| 6 | PASS | 5,278 canonical scores matched. |
| 7 | PASS | 5,278 model scores matched. |
| 8 | PASS | prepare_data and stan_data passed for each season. |
| 9 | PASS | 88 offline tests and 3 reference regressions passed. |
| 10 | PASS | 12 explicit integration tests passed. |
| 11 | PASS | Ordered headers and date formats checked. Four prior CSVs identical. |
| 12 | PASS | Counts, exceptions, exclusions and checksums matched replay. |
| 13 | PASS | Usage, audit and validation history updated. |
| 14 | PASS | Reference comparison below confirms unchanged model and simulation code. |
| 15 | PASS | Working tree review found no Experiment 001 infrastructure. |
| 16 | PASS | Report and proposed PR included. |

## Independent source-code review

The independent review was favorable. All three minor findings were resolved.

- The README now ties the 272 prepared games to the 2024 example.
- The schedule metadata test explicitly checks the 2016–2025 totals of 2,639 games and 5,278 team records.
- A new negative case confirms that the existing validator rejects canceled-game statistics when the team and opponent identifiers match. No production changes were needed.

After these changes, all 88 offline tests and all 12 historical integration tests passed using the existing generated seasons in `output/spec004` for integration.

## Model integrity, limitations and deviations

Git comparison against `111f92b90514ae05b786b4b1015088b88c38b1d1`
found no differences in `model.py` (including simulation and overtime),
`nfl.stan`, `nbinom.stan`, `poisson.stan`, `test_model.py` or
`reference_regression.py`. No dependency or scoring-method changes were needed.

No open blockers or unmet requirements. Verification reused the prior download
and an alternate output directory. Live availability was not rechecked.
Temporary input snapshots are outside version control. Upstream revisions
can change hashes. The two feeds share a provider and score equality cannot
rule out offsetting category errors. Staging protects against validation
failures, but file replacement is not atomic across the whole set. Sampling,
predictive evaluation and simulation performance studies were outside scope.

## Proposed pull request

**Title** — Support NFL regular seasons from 2016 through 2025

**Description**

Extend historical acquisition and validation across the 16-game and 17-game
eras. Normalize historical franchise identifiers while preserving source game
IDs. Document the canceled 2022 Buffalo–Cincinnati game and record any excluded
partial statistics in the manifest. Preserve both CSV formats and the existing
Bayesian model and simulation algorithms.

Validated 2,639 games and 5,278 team records across ten seasons. Every score
matched in both representations. All 88 unit tests, 12 integration tests and
3 reference regressions passed. The 2023 and 2024 CSVs remained byte-identical.
Generated datasets are excluded from the proposed change.
