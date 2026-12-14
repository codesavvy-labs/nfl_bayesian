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