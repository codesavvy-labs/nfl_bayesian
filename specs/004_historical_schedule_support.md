# Specification 004 — Historical NFL Schedule Support

**Project:** Andrew Mack Chapter 17 Python Conversion  
**Version:** 1.0  
**Branch:** feature/historical-schedule-support  
**Reference commit:** 111f92b90514ae05b786b4b1015088b88c38b1d1

## 1. Objective

Extend the existing historical NFL data acquisition and validation pipeline to support regular-season games from 2016 through 2025.

Support both 16-game and 17-game regular-season schedules, including documented schedule exceptions.

Preserve the mathematical model, simulation algorithms, scoring-event reconciliation requirements and existing model-compatible CSV format.

This enhancement is intended to be independently reviewed and merged into the Chapter 17 Python conversion repository.

## 2. Scope

### 2.1 In scope

- Historical season support from 2016 through 2025.
- Season-aware schedule validation.
- Historical team identifier normalization.
- Documented canceled-game handling.
- Historical scoring-event validation.
- Automated unit and integration testing.
- Documentation updates.

### 2.2 Out of scope

- Changes to Mack's Bayesian model.
- Changes to Stan models.
- Changes to simulation algorithms.
- Sportsbook data acquisition.
- Walk-forward model evaluation.
- Predictive performance measurements.
- Profitability analysis.
- Experiment 001 research infrastructure.

## 3. Existing implementation

The following files shall be reviewed before implementation:

- historical_data.py
- historical_integration.py
- research/teams.py
- test_historical_data.py
- test_model.py
- research/DATA_VALIDATION.md
- specs/002_historical_data_pipeline.md
- README.md
- VALIDATION.md

The current historical data implementation supports the 2023 and 2024 seasons and assumes 272 regular-season games, 544 team records and 17 games per team.

These assumptions shall be replaced with season-aware validation.

## 4. Supported seasons

Support the following completed NFL regular seasons:

| Season | Completed games | Team records | Games per team | Maximum week |
|---|---:|---:|---|---:|
| 2016 | 256 | 512 | 16 | 17 |
| 2017 | 256 | 512 | 16 | 17 |
| 2018 | 256 | 512 | 16 | 17 |
| 2019 | 256 | 512 | 16 | 17 |
| 2020 | 256 | 512 | 16 | 17 |
| 2021 | 272 | 544 | 17 | 18 |
| 2022 | 271 | 542 | 17, except BUF and CIN | 18 |
| 2023 | 272 | 544 | 17 | 18 |
| 2024 | 272 | 544 | 17 | 18 |
| 2025 | 272 | 544 | 17 | 18 |
| Total | 2,639 | 5,278 | | |

The 2022 Buffalo Bills and Cincinnati Bengals each completed 16 regular-season games.

The implementation shall continue to require 32 distinct NFL teams per season.

## 5. Season metadata

Introduce a centralized representation of season-specific schedule requirements.

Season metadata shall provide:

- Season identifier.
- Expected completed game count.
- Expected team record count.
- Standard number of games per team.
- Maximum regular-season week.
- Team-specific schedule exceptions.
- Explicitly documented canceled games.

Avoid distributing season-specific conditions throughout the acquisition and validation code.

Adding support for a subsequent completed season should require minimal changes to the schedule metadata and associated tests.

Do not automatically accept unsupported seasons.

## 6. Historical team normalization

Review historical nflverse team identifiers for all supported seasons.

The existing normalization implementation uses contemporary franchise names and does not explicitly support all historical identifiers.

Extend normalization as necessary to accommodate historical franchise names and abbreviations, including:

- San Diego Chargers.
- Oakland Raiders.
- Washington Redskins.
- Washington Football Team.

Historical identifiers shall map consistently to the corresponding existing canonical franchise identities.

For example, historical Oakland Raiders records shall use the same canonical franchise identity as Las Vegas Raiders records.

Verify the actual identifiers supplied by nflverse before adding mappings.

Requirements:

- Preserve existing canonical team names.
- Preserve existing supported abbreviations.
- Maintain 32 distinct canonical franchise identities.
- Reject unknown or ambiguous identifiers.
- Apply normalization consistently to schedules, statistics and game identifier validation.
- Document historical aliases and the rationale for franchise continuity.

Historical franchise normalization shall not introduce additional model teams.

## 7. Canceled-game handling

Explicitly support the canceled 2022 Week 17 Buffalo–Cincinnati game.

The implementation shall:

1. Recognize the specific canceled game using season, week and participating teams.
2. Verify that the source record does not represent a completed game.
3. Exclude the canceled game from completed-game datasets.
4. Ensure no partial-game statistics enter the generated datasets.
5. Record the exclusion and its reason in the validation manifest.
6. Validate that Buffalo and Cincinnati each completed 16 games.
7. Validate that the other 30 teams each completed 17 games.

The implementation shall accommodate the possibility that the upstream schedule source omits the canceled game entirely.

Any partial statistics associated with the canceled game shall be explicitly identified and excluded, not silently discarded.

Unexpected incomplete games, missing scores or unmatched statistics shall continue to cause validation failures.

Do not implement a general policy of ignoring games with missing final scores.

## 8. Historical data acquisition

Continue using the existing nflverse acquisition mechanism:

- nflreadpy.load_schedules()
- nflreadpy.load_team_stats() with weekly summary level.

Validate source availability and required field consistency for all supported seasons.

Preserve existing required-field validation.

If historical scoring fields are missing, inconsistent or have different semantics:

- Identify the affected seasons, games and fields.
- Document the discrepancy.
- Determine whether the discrepancy can be resolved without changing the mathematical model.
- Add regression tests for any proposed resolution.
- Do not silently substitute zero for missing scoring information.

If reliable reconciliation is not possible, report the issue and request guidance before introducing an alternative scoring methodology.

## 9. Schedule validation

Replace hardcoded schedule assumptions in historical_data.py with season-aware requirements.

For every supported season, verify:

- Expected number of completed games.
- Expected number of team records.
- Exactly 32 canonical teams.
- Expected number of games for each team.
- Valid regular-season week numbers.
- No duplicate game identifiers.
- No duplicate team appearances within a game.
- No team appearing more than once in a regular-season week.
- Exactly two opposing teams per completed game.
- Consistency between schedule and team-statistics records.
- Consistency between game identifiers, season, week and designated home and away teams.
- Valid game dates.
- Absence of unmatched statistics.

Preserve existing validation behavior except where explicitly modified by this specification.

Validation errors shall identify the affected season, game or team and the violated requirement.

## 10. Scoring-event reconciliation

Preserve the existing scoring-event reconciliation methodology.

For every team record, verify:

    Actual points =
        6 × touchdowns
        + 2 × safeties
        + 2 × successful two-point conversions
        + successful extra points
        + 3 × successful field goals

Preserve the existing treatment of:

- Rushing touchdowns.
- Passing touchdowns.
- Defensive touchdowns.
- Special-teams touchdowns.
- Fumble-recovery touchdowns.
- Safeties.
- Offensive two-point conversions.
- Defensive two-point conversions.
- Extra points.
- Field goals.

Both canonical and model-compatible representations shall reconcile exactly against recorded final scores.

Do not weaken scoring validation to accommodate historical data inconsistencies.

Document any previously unidentified scoring-event discrepancies.

## 11. Output compatibility

Preserve existing output filenames:

    canonical_<season>.csv
    model_<season>.csv
    manifest.json

Preserve existing CSV schemas, column ordering and date formats.

Preserve compatibility with:

    model.prepare_data(path, regular_season_input=True)

and:

    model.stan_data(prepared_games)

Each generated model-compatible dataset shall contain the expected number of completed games and 32 canonical teams.

No changes to model.py or the Stan models are authorized by this specification.

If an existing model interface prevents historical compatibility, document the issue and request guidance before modifying the model.

## 12. Validation manifest

Preserve existing manifest information, including:

- Requested seasons.
- Acquisition timestamp.
- Source identification.
- Dependency versions.
- Completed game counts.
- Team record counts.
- Schedule reconciliation counts.
- Canonical score reconciliation counts.
- Model score reconciliation counts.
- Validation status.
- Output file SHA-256 checksums.

Extend the manifest to include:

- Expected season game counts.
- Expected team record counts.
- Applicable schedule exceptions.
- Explicit canceled-game exclusions.
- Whether an excluded game was present in the source.
- Any associated excluded partial statistics.

Preserve existing staged output generation so that validation failures do not publish partially validated datasets.

## 13. Command-line interface

Preserve the existing command-line interface.

Example:

    python historical_data.py --seasons 2016 2017 2018 2019 2020 2021 2022 2023 2024 2025 --out output/historical

Requirements:

- Accept any supported season.
- Accept multiple supported seasons.
- Reject unsupported seasons.
- Reject duplicate season arguments.
- Preserve the existing output directory option.
- Report completed game and team record counts.
- Report validation failures clearly.
- Return a nonzero exit status on failure.

## 14. Automated unit testing

Extend the existing test suite.

Unit tests shall not require network access.

### 14.1 Schedule metadata tests

Verify:

- Every supported season has valid metadata.
- Expected game and team record counts are internally consistent.
- Both schedule eras are supported.
- The 2022 exception is represented correctly.
- Unsupported seasons are rejected.

### 14.2 Schedule validation tests

Include synthetic datasets covering:

- A valid 16-game schedule.
- A valid 17-game schedule.
- A valid 2022 schedule with the documented exception.
- Incorrect total game counts.
- Incorrect team record counts.
- Incorrect individual team game counts.
- Duplicate games.
- Duplicate team appearances.
- Missing teams.
- Invalid regular-season week numbers.
- Unexpected incomplete games.
- Unmatched team statistics.

Synthetic schedules shall be internally consistent.

### 14.3 Canceled-game tests

Verify:

- The documented canceled game is excluded.
- The canceled game may be absent from the source.
- Associated partial statistics are explicitly excluded.
- Unexpected canceled or incomplete games cause failures.
- A completed game is not silently discarded.
- The 2022 team-specific game counts are enforced.

### 14.4 Team normalization tests

Verify:

- Existing canonical names remain unchanged.
- Existing abbreviations remain supported.
- Verified historical aliases map correctly.
- Historical aliases do not create additional canonical teams.
- Unknown identifiers are rejected.
- Historical game identifiers reconcile with normalized teams.

### 14.5 Regression tests

All existing model tests shall continue to pass.

Existing historical validation tests shall continue to verify their original requirements.

Tests containing assumptions that are intentionally changed by this specification shall be updated to reflect the new requirements without weakening unrelated validation.

For example, the existing CLI test that treats 2022 as unsupported shall be updated.

## 15. Historical integration testing

Extend historical_integration.py to validate generated datasets for all ten supported seasons.

For each season, verify:

- Output file existence.
- Manifest checksum correctness.
- Expected completed game count.
- Expected team record count.
- Expected per-team game counts.
- Exactly 32 canonical teams.
- Unique game and team records.
- Canonical and model-compatible dataset consistency.
- Exact scoring reconciliation.
- Successful model.prepare_data() execution.
- Successful model.stan_data() execution.
- Expected Stan game count.
- Expected Stan team count.

Preserve existing 2023 scoring-event regression checks.

Add regression checks for historical scoring discrepancies discovered during implementation.

Historical integration tests shall remain explicitly executable after data acquisition.

Do not introduce network-dependent tests into the default unit-test execution.

## 16. Implementation sequence

### Phase 1 — Source inspection

Review the existing implementation, tests and documentation.

Inspect actual nflverse source schemas and historical team identifiers.

Identify historical data inconsistencies before making broad changes.

### Phase 2 — Season metadata and normalization

Implement centralized schedule metadata.

Extend historical team normalization.

Add associated unit tests.

### Phase 3 — Historical validation

Implement season-aware schedule validation and explicit canceled-game handling.

Extend manifest generation.

Add positive and negative validation tests.

### Phase 4 — Historical data verification

Generate and validate datasets incrementally.

Suggested sequence:

1. 2023 and 2024 — existing supported seasons.
2. 2016 — earliest supported season.
3. 2020 — final 16-game season.
4. 2021 — first 17-game season.
5. 2022 — documented canceled-game exception.
6. 2025 — latest supported completed season.
7. All remaining supported seasons.
8. Combined acquisition and validation of all ten seasons.

Investigate and document discrepancies before proceeding.

### Phase 5 — Integration and regression testing

Execute the complete existing and new unit-test suites.

Execute historical integration tests for all ten seasons.

Verify model compatibility without modifying the model.

### Phase 6 — Documentation and review

Update documentation.

Produce an implementation report.

Present changes for review before committing or submitting a pull request.

## 17. Documentation requirements

Update applicable documentation to describe:

- Supported historical seasons.
- Schedule-era differences.
- The 2022 canceled-game exception.
- Historical franchise normalization.
- Historical acquisition commands.
- Validation commands.
- Generated datasets.
- Manifest additions.
- Known limitations.
- Verified integration results.

Preserve prior validation history.

Clearly distinguish newly verified results from previous verification results.

## 18. Implementation report

Provide a report containing:

- Summary of changes.
- Files added and modified.
- Historical source schemas and identifiers encountered.
- Historical data discrepancies and resolutions.
- Unit-test execution results.
- Integration-test execution results.
- Per-season validation results.
- Total validated games and team records.
- Confirmation of model compatibility.
- Confirmation that mathematical model and simulation files remain unchanged.
- Outstanding issues or limitations.
- Suggested pull request title and description.

Do not claim successful verification for tests or acquisition steps that were not executed.

## 19. Acceptance criteria

The enhancement is complete when:

1. All ten supported seasons can be acquired and validated.
2. Exactly 2,639 completed games and 5,278 team records are validated.
3. All season-specific and team-specific schedule requirements are satisfied.
4. The documented 2022 canceled game is correctly handled.
5. Historical franchise identities are consistently normalized.
6. Every canonical team record reconciles exactly with its recorded final score.
7. Every model-compatible team record reconciles exactly with its recorded final score.
8. All generated datasets are compatible with the existing model preparation and Stan data interfaces.
9. All existing and new automated unit tests pass.
10. All historical integration tests pass.
11. Output schemas remain backward compatible.
12. Validation manifests accurately describe generated datasets.
13. Documentation is updated.
14. No mathematical model or simulation algorithm changes have been introduced.
15. No Experiment 001 research infrastructure has been introduced.
16. The implementation report is complete.

If any acceptance criterion cannot be satisfied, report the blocker and request guidance.

## 20. Development constraints

- Work on feature/historical-schedule-support.
- Keep changes focused on this specification.
- Prefer existing dependencies.
- Avoid unrelated refactoring.
- Preserve existing mathematical behavior.
- Do not weaken validation to obtain passing results.
- Do not commit generated datasets or large artifacts.
- Do not commit, push, merge or submit a pull request without explicit authorization.
- Document deviations from the specification.
- Request guidance before making decisions that affect model fidelity or historical scoring semantics.