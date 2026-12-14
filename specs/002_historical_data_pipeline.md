# Specification 002 — Historical Data Acquisition, Transformation and Validation

**Date:** December 13, 2026  
**Status:** Proposed  
**Project:** NFL Bayesian Modeling

## 1. Objective

Implement a reproducible historical NFL data pipeline using nflverse through nflreadpy.

The pipeline shall acquire, normalize, validate and transform historical NFL data into a format compatible with the existing Bayesian model.

The implementation shall preserve the existing statistical methodology and provide a foundation for historical out-of-sample backtesting.

## 2. Background

Exploratory research established the following:

- The 2023 and 2024 regular seasons contain 544 games and 1,088 team-game records.
- Initial nflverse score reconstruction identified 39 discrepancies caused by omission of fumble recovery touchdowns.
- Including fumble recovery touchdowns resulted in exact score reconciliation for all 1,088 records.
- Comparison against Andrew Mack's 2023 reference dataset identified 14 scoring discrepancies.
- Play-by-play investigation supported corrections involving nine safeties, two omitted special-teams touchdowns, one defensive two-point conversion and two unsupported defensive touchdowns.

Supporting research is documented in `research/DATA_VALIDATION.md` and the existing research scripts.

## 3. Scope

### In scope

- Historical data acquisition.
- Configurable season selection.
- Team identifier normalization.
- Canonical scoring dataset generation.
- Data integrity validation.
- Model-compatible dataset generation.
- Automated testing.
- Dependency management.
- Documentation.

### Out of scope

- Changes to Stan models.
- Changes to statistical priors.
- Changes to scoring simulation algorithms.
- Changes to overtime simulation.
- Model performance optimization.
- Historical backtesting implementation.
- Sportsbook line acquisition.
- Website publication.

## 4. Functional Requirements

### FR-001 — Data Acquisition

Acquire historical NFL team statistics and schedule data through nflreadpy.

Support one or more explicitly specified seasons.

Initially support the 2023 and 2024 seasons.

Restrict generated datasets to regular-season games.

Do not silently substitute another season or include postseason games.

### FR-002 — Team Identifier Normalization

Implement a centralized, reusable team identifier normalization function.

Support the team abbreviations and full team names required by the existing model.

Explicitly handle the Los Angeles Rams abbreviation variants `LA` and `LAR`.

Reject unknown team identifiers with actionable diagnostic messages.

### FR-003 — Canonical Dataset

Generate one record per team per game.

Preserve the following logical fields:

| Field | Description |
|---|---|
| season | NFL season |
| week | Regular-season week |
| game_id | Unique game identifier |
| date | Game date |
| team | Normalized team identifier |
| opponent | Normalized opponent identifier |
| venue | Home or road designation |
| actual_points | Recorded final score |
| rushing_tds | Rushing touchdowns |
| passing_tds | Passing touchdowns |
| def_tds | Defensive touchdowns |
| special_teams_tds | Special-teams touchdowns |
| fumble_recovery_tds | Fumble recovery touchdowns |
| safeties | Safeties scored |
| offensive_two_point_conversions | Successful offensive conversions |
| defensive_two_point_conversions | Successful defensive conversions |
| extra_points | Successful extra-point kicks |
| field_goals | Successful field goals |

Source field mappings shall be explicitly documented.

Scoring categories shall be preserved independently of model-specific aggregation.

The implementation shall not infer scoring categories solely from unexplained differences in final scores.

### FR-004 — Score Reconstruction

Reconstruct each team's final score using:

- Six points per touchdown.
- Two points per safety.
- Two points per successful offensive conversion.
- Two points per successful defensive conversion.
- One point per successful extra-point kick.
- Three points per successful field goal.

The touchdown calculation shall include rushing, passing, defensive, special-teams and fumble recovery touchdowns.

The pipeline shall detect and report unsupported scoring events or overlapping scoring categories rather than silently adjusting the reconstructed score.

### FR-005 — Data Integrity Validation

Validate:

- Required columns are present.
- Required values are not null.
- Scoring counts are nonnegative integers.
- Team identifiers are recognized.
- Team-game records are unique.
- Each game contains exactly two opposing teams.
- Opponent and venue information is consistent.
- Schedule and team statistics records reconcile.
- Reconstructed scores exactly match recorded scores.

For the complete 2023 and 2024 regular seasons, require 272 games and 544 team-game records per season.
Validate each season independently after team normalization.

- Require exactly 32 distinct teams matching the full set of recognized NFL teams.
- Require exactly 17 games per team and at most one appearance per team in any regular-season week.
- Report the season, affected teams and failed requirements. Include actual counts for count failures and the week for repeated appearances.

Validation failures shall produce actionable diagnostics and a nonzero process exit status.

Invalid datasets shall not be published as successful model-ready outputs.

### FR-006 — Model-Compatible Adapter

Generate a dataset compatible with the existing `model.py` input interface.

Preserve the existing input schema:

- game_id
- date
- week
- team
- venue
- total_points
- rush_td
- pass_td
- safeties
- two_pointConv
- extra_points
- field_goals
- defense_td

Map defensive, special-teams and fumble recovery touchdowns into the legacy `defense_td` category.

Map successful offensive and defensive two-point conversions into the legacy `two_pointConv` category for compatibility.

Document that combining defensive and offensive conversions is a legacy model limitation, not a claim that the events are statistically equivalent.

Inspect the existing model's data preparation logic before implementing the adapter.

Do not duplicate transformations already performed by `model.py`.

Validate that the resulting model-compatible dataset also reconstructs the recorded final scores.

### FR-007 — Reference Dataset Preservation

Preserve `NFL_dataRaw.csv` unchanged.

Do not use the reference dataset as a required input to the independent data pipeline.

Retain reference comparison as an optional research and verification workflow.

Do not introduce redistribution of the reference dataset or additional third-party reference materials.

### FR-008 — Command-Line Interface

Provide a dedicated command-line entry point for historical data generation.

Support:

- Explicit season selection.
- Configurable output directory.
- Help documentation.
- Clear validation summaries.

Proposed invocation:

`python historical_data.py --seasons 2023 2024 --out output/historical`

Generate separate canonical and model-compatible datasets for each requested season.

### FR-009 — Data Provenance

Record:

- Requested seasons.
- Data source.
- Acquisition timestamp.
- Relevant dependency versions.
- Number of games.
- Number of team-game records.
- Validation results.
- Output file checksums.

Generate a machine-readable provenance manifest.

### FR-010 — Repository Hygiene

Generated datasets, caches, manifests and diagnostic reports shall be excluded from Git through appropriate output-directory exclusions.

Preserve specifications, documentation, source code and automated tests as repository artifacts.

Do not commit or push changes without explicit authorization.

## 5. Nonfunctional Requirements

### NFR-001 — Reproducibility

Identical source data and transformation configuration shall produce identical dataset contents and ordering.

Acquisition timestamps may differ.

### NFR-002 — Maintainability

Separate data acquisition, normalization, validation and model adaptation into independently testable functions.

Avoid duplicated team mappings and scoring formulas.

### NFR-003 — Error Handling

Report errors clearly.

Do not silently replace missing values, discard unmatched records or suppress validation failures.

### NFR-004 — Compatibility

Preserve existing model-fitting and simulation workflows introduced by Specification 001.

All existing automated tests shall continue to pass.

### NFR-005 — Dependencies

Document and declare all required dependencies, including nflreadpy and any directly required Polars, pandas or PyArrow dependencies.

Avoid unnecessary dependencies.

## 6. Automated Test Requirements

Implement tests covering:

- Team identifier normalization.
- Los Angeles Rams abbreviation variants.
- Unknown team identifiers.
- Required schema validation.
- Missing scoring values.
- Negative scoring counts.
- Duplicate team-game records.
- Missing opponent records.
- Inconsistent venue information.
- Ordinary offensive scoring.
- Defensive touchdowns.
- Special-teams touchdowns.
- Fumble recovery touchdowns.
- Safeties.
- Offensive two-point conversions.
- Defensive two-point conversions.
- Score reconstruction failures.
- Model-compatible transformation.
- Deterministic output ordering.
- Provenance manifest generation.
- Invalid command-line arguments.

Use synthetic or locally constructed fixtures for automated unit tests.

Unit tests shall not require network access or full Stan sampling.

Negative tests shall preserve 272 distinct games and 544 team-game records while
omitting a team, distributing games unevenly, or repeating a team within a week
despite each team playing 17 games.

Separate historical integration tests shall verify the full normalized team set,
per-team game counts and weekly uniqueness for each generated season.

## 7. Historical Regression Cases

Include regression coverage for scoring scenarios identified during exploratory research:

| Season | Week | Team | Scenario |
|---|---|---|---|
| 2023 | 1 | Dallas | Blocked field goal return touchdown |
| 2023 | 4 | NY Jets | Safety resulting from an end-zone penalty |
| 2023 | 5 | NY Jets | Intentional grounding safety |
| 2023 | 11 | Detroit | Fumble resulting in a safety |
| 2023 | 13 | Indianapolis | Blocked punt return touchdown |
| 2023 | 13 | Tennessee | Defensive two-point conversion |
| 2023 | 15 | Cincinnati | No defensive touchdown |
| 2023 | 17 | Indianapolis | No defensive touchdown |

Verify the remaining documented discrepancies through historical integration testing.

Do not hardcode corrections to individual historical records in the production transformation logic.

## 8. Acceptance Criteria

| ID | Acceptance criterion |
|---|---|
| AC-001 | All existing automated tests pass. |
| AC-002 | All newly implemented automated tests pass. |
| AC-003 | 2023 produces 272 games and 544 team-game records. |
| AC-004 | 2024 produces 272 games and 544 team-game records. |
| AC-005 | All 1,088 canonical records reconcile exactly with recorded scores. |
| AC-006 | All model-compatible records reconcile exactly with recorded scores. |
| AC-007 | No duplicate or unmatched team-game records exist. Each season includes all 32 recognized teams, each playing 17 games with at most one game per week. |
| AC-008 | Generated model-compatible data is accepted by the existing model's preparation workflow. |
| AC-009 | Original reference dataset remains unchanged. |
| AC-010 | Stan source files and statistical methodology remain unchanged. |
| AC-011 | Provenance manifests are generated successfully. |
| AC-012 | Generated artifacts are excluded from Git. |
| AC-013 | Repeated transformations of identical input data produce identical dataset contents. |
| AC-014 | README documents installation, execution, validation and known limitations. |

## 9. Implementation Constraints

Review existing source code, tests, Specification 001 and exploratory research scripts before implementation.

Reuse validated research findings where appropriate.

If existing source schemas or model interfaces conflict with this specification, identify the conflict explicitly.

Do not silently change statistical assumptions to resolve implementation difficulties.

Do not perform full Stan sampling during implementation.

Do not modify unrelated functionality.

## 10. Implementation Report

Upon completion, provide:

- Files created and modified.
- Requirements implemented.
- Automated test results.
- Historical integration test results, if performed.
- Acceptance criteria verification status.
- Dependencies added or changed.
- Known limitations.
- Deviations from the specification.
- Outstanding verification activities.

Clearly distinguish verified results from unverified claims.

Do not commit or push changes.

## 11. Attribution

The existing Bayesian model is based on Andrew Mack's *Bayesian Sports Models in R*.

Independent historical NFL data is obtained through nflverse using nflreadpy.

Preserve appropriate attribution and applicable licensing information. Do not assume that attribution alone grants redistribution rights.