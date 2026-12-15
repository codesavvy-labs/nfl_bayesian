# NFL Bayesian Model — Reference Validation

## 1. Purpose

Validate the Python implementation against Andrew Mack's published R implementation in *Bayesian Sports Models in R*, Chapter 17, NFL Log-Linear Poisson Model.

Validation date: December 13, 2026.

## 2. Test Environment

- OS: WSL2 Ubuntu 24.04
- Python: 3.12.3
- GCC: 13.3.0
- GNU Make: 4.3
- CmdStan: 2.40.0
- Dataset: NFL_dataRaw.csv
- Games: 272
- Teams: 32

## 3. Sampling Configuration

| Parameter | Value |
|---|---:|
| Chains | 4 |
| Warmup iterations per chain | 5,000 |
| Posterior draws per chain | 10,000 |
| Total posterior draws | 40,000 |
| Matchup simulations | 100,000 |
| Mack's matchup simulations | 10,000 |

## 4. Reference Test 1 — Dallas vs. Carolina

Reference: Chapter 17, page 289.

| Metric | Reference (R) | Python |
|---|---:|---:|
| Home win probability | 0.84020 | 0.84054 |
| Away win probability | 0.15890 | 0.15802 |
| Tie probability | 0.00090 | 0.00144 |
| Home team total | 32 | 31 |
| Away team total | 14 | 14 |
| Full game total | 47 | 47 |
| Home spread | -17 | -17 |
| Away spread | 17 | 17 |

Execution time: 115.692 seconds.

Result: Close numerical agreement with the published reference.

## 5. Reference Test 2 — Dallas vs. Dallas

Reference: Chapter 17, page 290.

Purpose: Isolate home-field advantage by simulating identical teams.

| Metric | Reference (R) | Python |
|---|---:|---:|
| Home win probability | 0.53970 | 0.52861 |
| Away win probability | 0.45670 | 0.46829 |
| Tie probability | 0.00360 | 0.00310 |
| Home team total | 27 | 27 |
| Away team total | 26 | 26 |
| Full game total | 54 | 54 |
| Home spread | -2 | -2 |
| Away spread | 2 | 2 |

Execution time: 122.745 seconds.

Result: Exact agreement in all median scoring and spread metrics. Home win probability differs by 1.109 percentage points.

## 6. Stan Sampling Diagnostics

Both full reference runs reported satisfactory diagnostics:

- Tree depth
- No divergent transitions
- E-BFMI
- Effective sample size
- Rank-normalized split R-hat

## 7. Software Unit Tests

All four initial tests passed:

- test_data
- test_points
- test_simulation
- test_metrics

## 8. Implementation Notes

- Explicit writable NumPy copies are required when modifying simulated scores during overtime.
- Identical-team matchups are permitted for home-field advantage analysis.
- Team totals, game totals and margins of victory are calculated using independent medians. These values are not necessarily additive.

## 9. Limitations

The reference comparisons provide evidence of implementation correctness but do not establish complete equivalence or predictive accuracy.

Differences may arise from random sampling, posterior estimation or implementation details.

Formal statistical acceptance tolerances have not yet been established.

Historical out-of-sample backtesting is required before evaluating forecasting performance.

## 10. Conclusion

The Python implementation demonstrates close agreement with both published reference examples and provides a reproducible starting point for further model development.
## 11. Specification 001 — Independent Fitting and Simulation

Validation date: December 13, 2026.

### Implementation

Implemented using Codex against the requirements in `specs/001_separate_fit_simulation.md`.

Reported agent implementation time: 1 minute 41 seconds.

### Automated Verification

- Original tests: 5 passed.
- Additional test cases: 18 passed.
- Total: 23 passed.
- Independent test execution time: 0.87 seconds.
- Existing posterior archive compatibility verified.
- Posterior serialization round-trip verified.
- No reported modifications to Stan source files.
- No new external dependencies.

### Integration Verification

Independent model fitting:

- Historical games: 272.
- Chains: 4.
- Warmup iterations per chain: 5,000.
- Posterior draws per chain: 10,000.
- Total posterior draws: 40,000.
- All reported Stan sampling diagnostics satisfactory.
- Execution time: 114.917 seconds.
- Posterior archive size: approximately 227 MiB.

Independent simulation using the original posterior archive:

- Matchup: Dallas Cowboys vs. Dallas Cowboys.
- Simulations: 100,000.
- Execution time: 2.838 seconds.
- All eight reference metrics matched the original implementation.

Independent simulation using the newly fitted posterior archive:

- Matchup: Dallas Cowboys vs. Dallas Cowboys.
- Simulations: 100,000.
- Execution time: 2.801 seconds.
- All eight reference metrics matched the original implementation.

### Performance Comparison

| Workflow | Execution time |
|---|---:|
| Original combined fitting and simulation | 122.745 seconds |
| Simulation using original posterior | 2.838 seconds |
| Simulation using newly fitted posterior | 2.801 seconds |

Reusing the fitted posterior reduced repeated matchup execution time by approximately 97.7%, representing a speedup of approximately 43 times.

Initial model fitting remains necessary.

### Code Review

Implementation reviewed against Specification 001.

No blocking defects identified.

Future improvements:

- Atomic posterior archive writes.
- Posterior provenance and version metadata.
- Further isolation of unit tests from historical datasets.
- Evaluation of posterior archive storage requirements.

### Disposition

Specification 001 accepted.

Numerical regression and integration verification passed.

Predictive accuracy remains to be evaluated through historical out-of-sample backtesting.
## Specification 002 — Historical Data Pipeline

**Validation date:** December 14, 2026  
**Status:** Verified and approved

### Independent Verification Results

| Verification | Result |
|---|---|
| Unit tests | 63 passed |
| Historical integration tests | 3 passed |
| 2023 regular-season games | 272 |
| 2024 regular-season games | 272 |
| Total team-game records | 1,088 |
| Canonical score reconciliation | 100% |
| Model-compatible score reconciliation | 100% |
| Schedule completeness | Passed |
| Dataset SHA-256 reproducibility | Passed |
| Original reference dataset integrity | Preserved |
| Stan source changes | None |

### Code Review

Initial human code review identified a specification deficiency involving individual team schedule completeness.

The specification was amended to require:

- Exactly 32 recognized teams per season.
- Exactly 17 games per team.
- No duplicate team appearances within a regular-season week.
- Actionable validation diagnostics.

Codex implemented the additional requirements and three negative tests.

Independent regression testing passed. All four generated dataset checksums remained unchanged following the correction.

Final source code review approved the correction.

### Known Limitations

- Specification 002 initially supported complete 2023 and 2024 regular seasons.
- Legacy scoring-category aggregation remains unchanged.
- Raw upstream data snapshots are not retained.
- Dataset publication is not atomic across the complete output file set.
- Exact score reconciliation does not eliminate the possibility of offsetting scoring-category errors.
- Statistical effects of the corrected historical data remain unverified.

### Disposition

Specification 002 is approved for local repository commit.

Historical backtesting, posterior comparisons and predictive accuracy measurements are deferred to Specification 003.

## Specification 004 — Historical schedules

The original ten-season acquisition produced 2,639 games and 5,278 team
records. The complete-specification review corrected the totals in sections
4 and 19 and reproduced all 20 CSV hashes from saved nflverse inputs.
Both 2023 and 2024 CSV pairs matched the previous local outputs byte for byte.

The follow-up verification passed 87 offline tests, 12 historical integration
tests and 3 reference regressions. All ten seasons passed both scoring checks,
model preparation and Stan data construction with 32 teams each.

See the [implementation report](specs/004_implementation_report.md),
[source audit](research/DATA_VALIDATION.md) and
[reproduction commands](README.md#historical-regular-season-data-specifications-002-and-004).
