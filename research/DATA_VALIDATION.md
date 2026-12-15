# nflverse Historical Data Validation

## December 13, 2026 — Scoring Reconciliation

### Dataset

- Source: nflverse via nflreadpy
- Seasons: 2023 and 2024
- Regular-season games: 544
- Team-game records: 1,088

### Initial Results

- Exact score matches: 1,049
- Discrepancies: 39
- Every discrepancy represented an undercount of exactly six points.

### Root Cause

The initial scoring reconstruction formula omitted the `fumble_recovery_tds` field.

All 39 discrepant records contained exactly one fumble recovery touchdown.

### Corrective Action

Include `fumble_recovery_tds` in the touchdown scoring calculation.

### Final Results

- Exact score matches: 1,088
- Remaining discrepancies: 0
- Score reconciliation: 100%

### Limitations

Score reconciliation establishes consistency between reconstructed scoring events and recorded final scores for the examined seasons.

It does not establish equivalence between individual scoring categories in nflverse and Andrew Mack's reference dataset.

Category-level reconciliation remains necessary before substituting the independent dataset into the validated Bayesian model.
## Reference Dataset Reconciliation

### December 13, 2026

The 2023 regular-season nflverse dataset was compared against the reference dataset accompanying Andrew Mack's *Bayesian Sports Models in R*.

### Results

- Matched team-game records: 544
- Reference score reconciliation: 530 of 544 (97.43%)
- nflverse score reconciliation: 544 of 544 (100%)
- Scoring discrepancies investigated: 14

### Findings

Play-by-play analysis supported the following corrections:

- Nine omitted safeties.
- Two omitted special-teams touchdowns.
- One omitted defensive two-point conversion.
- Two incorrectly recorded defensive touchdowns.

### Data Pipeline Requirements

- Preserve distinct scoring-event categories.
- Distinguish offensive and defensive two-point conversions.
- Centralize team identifier normalization.
- Require exact score reconciliation for every team-game record.
- Preserve the original reference dataset without modification.
- Perform model-specific scoring-category aggregation separately from historical data acquisition.

### Limitations

Team statistics and play-by-play records were both obtained through nflverse. Their agreement establishes consistency across data representations but does not constitute completely independent source verification.

The effect of the corrected scoring data on posterior parameter estimates and predictive accuracy has not yet been measured.

No changes to the existing statistical model were made during this investigation.

## Specification 004 historical source audit

The 2016–2025 nflverse regular-season schedules and weekly statistics
contained 2,639 completed games and 5,278 team records. All required scoring
fields were present. Every canonical and model-compatible score matched the
schedule using the existing formula. No new scoring discrepancies surfaced.

Schedules and game IDs used SD in 2016 and OAK through 2019. Weekly team
identifiers used LAC and LV throughout. Both sources used WAS across the
Washington name changes. To keep each franchise in one of the same 32 model
teams, normalization accepts these aliases in addition to canonical names.

| Historical aliases | Canonical franchise |
| --- | --- |
| SD, San Diego Chargers | Los Angeles Chargers (LAC) |
| OAK, Oakland Raiders | Las Vegas Raiders (LV) |
| Washington Redskins, Washington Football Team | Washington Commanders (WAS) |

Original game IDs remain intact for joins and provenance. The canceled
2022 Week 17 Buffalo at Cincinnati game was absent from both downloads.
Synthetic tests cover a schedule entry without final scores and partial
statistics with or without that entry. A populated final score triggers
a failure because it conflicts with the documented cancellation.
