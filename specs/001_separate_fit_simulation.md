# Specification 001 — Separate Model Fitting and Matchup Simulation

## Objective

Enable independent execution of Bayesian model fitting and NFL matchup simulation using persisted posterior samples.

Eliminate unnecessary Stan sampling when predicting multiple matchups using the same fitted model.

## Constraints

- Preserve the existing statistical methodology.
- Do not modify any Stan source files.
- Preserve existing scoring and overtime simulation algorithms.
- Preserve existing default random seeds.
- Maintain backward compatibility with existing command-line arguments.
- Maintain support for identical-team matchups.
- Preserve existing attribution and copyright notices.
- Do not introduce new external dependencies.
- Do not push changes to a remote Git repository.

## Functional Requirements

### FR-001 — Independent Model Fitting

Introduce a `--fit-only` command-line option.

When specified:

- Load and prepare historical data.
- Fit the Bayesian model.
- Report Stan sampling diagnostics.
- Save posterior samples and ordered team names.
- Generate posterior summary and model-related visualizations.
- Do not execute matchup simulations.

### FR-002 — Independent Matchup Simulation

Introduce a `--simulate-only` command-line option.

When specified:

- Load previously saved posterior samples and ordered team names.
- Execute the requested matchup simulation.
- Calculate and display prediction metrics.
- Generate simulation CSV files and score distribution visualization.
- Do not invoke Stan sampling or require access to the historical dataset.

### FR-003 — Posterior File Selection

Introduce a `--posterior` command-line argument accepting a filesystem path.

Default to `posterior.npz` within the selected output directory.

Preserve compatibility with existing posterior files.

### FR-004 — Posterior Persistence

Extract posterior serialization and deserialization into independently testable functions:

- `save_posterior(path, params, teams)`
- `load_posterior(path)`

Preserve numerical precision, array dimensions and team ordering.

Use `allow_pickle=False` when loading NumPy archives.

Validate required parameters and compatible array dimensions.

### FR-005 — Error Handling

Provide clear error messages for:

- Missing posterior files.
- Invalid or corrupted posterior files.
- Missing required posterior parameters.
- Incompatible parameter dimensions.
- Unknown team names.
- Nonpositive simulation counts.
- Conflicting execution-mode arguments.

### FR-006 — Visualization Separation

Separate the existing `plot_results()` responsibilities into:

- Historical data and model-fitting visualizations.
- Matchup simulation visualizations.

Simulation-only execution must not require a CmdStan fit object.

### FR-007 — Reproducibility

Introduce the following optional arguments:

- `--fit-seed`, default 1.
- `--simulation-seed`, default 1.

Pass these seeds explicitly to their respective operations.

### FR-008 — Backward Compatibility

When neither `--fit-only` nor `--simulate-only` is specified, retain the existing combined fitting and simulation workflow.

Preserve `--prepare-only` and `--compare` behavior.

Reject incompatible combinations of execution modes.

## Verification Requirements

All five existing unit tests must continue to pass.

Add automated tests covering:

1. Posterior serialization and deserialization round trip.
2. Preservation of team ordering.
3. Preservation of posterior array values and dimensions.
4. Missing posterior file handling.
5. Invalid posterior archive handling.
6. Missing required parameter handling.
7. Incompatible parameter dimension handling.
8. Identical simulation results before and after posterior serialization using the same random seed.
9. Simulation-only execution without invoking Stan.
10. Fit-only execution without invoking matchup simulation.
11. Conflicting command-line argument handling.
12. Unknown team and invalid simulation count handling.

Use synthetic posterior parameters for unit tests.

Use temporary directories for generated test artifacts.

Do not require full Stan sampling during unit testing.

## Acceptance Criteria

- All existing and new unit tests pass.
- Existing posterior archives remain usable.
- Simulation-only mode requires neither historical data nor Stan sampling.
- Identical posterior samples, team ordering and simulation seeds produce identical simulation results.
- Existing statistical algorithms remain unchanged.
- Existing combined execution mode remains functional.
- README.md documents all execution modes and provides command-line examples.
- Generated posterior and simulation artifacts remain excluded from Git.

## Deliverables

- Updated model.py.
- Updated test_model.py.
- Updated README.md.
- Test execution results.
- Summary of implementation changes.
- Identification of any deviations from this specification.

Do not commit changes automatically. Changes must be reviewed before committing.