# NFL Bayesian model — Chapter 17 Python port

Based on the supplied R implementation by Andrew Mack, Bayesian Sports Modeling in R, chapter 17. Keep attribution; verify redistribution rights before publishing the supplied data or derived source publicly.

## WSL Ubuntu setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -c 'import cmdstanpy; cmdstanpy.install_cmdstan(cores=4)'
pytest -q
```
Fitting requires CmdStan, a C++ toolchain and make (Ubuntu users can install the build tools with `sudo apt install build-essential python3-venv`). Simulation from a saved archive can skip CmdStan installation and needs no historical CSV.

## Execution modes

By default, files go to `output/`. Use `--out` to select another directory. Each run replaces files with the same names, so use separate directories to keep multiple predictions.

```bash
# Prepare games.csv and rankings.csv without fitting
python model.py --prepare-only --data NFL_dataRaw.csv

# Fit once and save output/posterior.npz
python model.py --fit-only --fit-seed 1

# Reuse that fit for different matchups
python model.py --simulate-only --home "Dallas Cowboys" --away "Carolina Panthers"
python model.py --simulate-only --posterior output/posterior.npz --out output/rematch \
    --home "Carolina Panthers" --away "Dallas Cowboys" --simulations 10000 --simulation-seed 42

# Combined fit and simulation with a short smoke test
python model.py --draws 100 --warmup 100 --chains 2 --simulations 1000

# Run 12 additional distribution fits before the combined workflow
python model.py --compare
```

The short run is only a smoke test. The default fit uses four chains with 5,000 warmup and 10,000 retained draws per chain. Fitting prints diagnostics and writes the prepared tables, posterior summary, rankings, trace and team-strength plots. The archive stores posterior draws and team names in model order. `--posterior PATH` overrides `<out>/posterior.npz` for both saving and loading.

Simulation prints prediction metrics and writes `simulations.csv`, `metrics.csv` and `scores.png`. Use exact team names from the fit. Both sides may use the same team. The default is 10,000 simulations. Both seeds default to 1. Reuse the same archive, matchup, count and simulation seed to reproduce a prediction.

Choose at most one of `--prepare-only`, `--fit-only` and `--simulate-only`. With none selected, the model fits and then simulates. `--compare` works with the combined workflow or `--fit-only` and uses the fit seed.

## Scope and known limitations

- Main Stan likelihood and priors preserved; updated legacy array declarations and Dirichlet literal syntax. Unit tests use synthetic posterior draws and do not run MCMC.
- The comparison models use explicit Normal(0,5) log-rate and Gamma(.01,.01) negative-binomial shape priors, not guaranteed identical to the version-dependent brms defaults. Compare before drawing conclusions.
- Original cutoff and defensive TD aggregation retained. The source uses final game scores/counts (including overtime) for training but treats simulated scores as regulation. No correction applied.
- Original simulation can produce more successful conversions than touchdowns; independent attempt draws and Poisson multipliers are retained deliberately for baseline fidelity. It also applies home advantage to safety/conversion simulation but not their fitting likelihoods, and draws independent posterior indices for the two teams. These should be investigated in a separate corrected model.
- Overtime is a rough historical approximation, not a rules-accurate simulation. Scaling and rounding can generate unrealistic point totals. Do not use as a current NFL overtime rules implementation.
- Positive-only log intercepts imply baseline rates >=1 even for rare scoring events; retained from source, needs posterior predictive checks.
- Team-strength plots use medians and 90% credible intervals rather than density ridges; random draws are vectorized and will not reproduce R's random sequence. The fair coin and 60% possession choice are collapsed to their equivalent marginal probability. Tie probability is calculated directly from final scores.
- Median margin is a model spread estimate, not necessarily a market-equivalent fair spread. No out-of-sample validation yet.

## Historical regular-season data (Specification 002)

Activate the virtual environment from setup and install `pip install -r requirements.txt`.
Generation uses nflverse via nflreadpy and Polars. It needs network access for
uncached downloads. It does not read the Mack CSV or require CmdStan or PyArrow.
The original model tests still use the local reference CSV.

```bash
python historical_data.py --help
python historical_data.py --seasons 2023 2024 --out output/historical
python -m pytest -q                        # offline suite
python -m pytest -q historical_integration.py  # checks both generated seasons in output/historical
python model.py --prepare-only --regular-season-input --data output/historical/model_2024.csv --out output/prepared_2024
```

Select either season alone with e.g. `--seasons 2023`. Only complete 2023 and
2024 seasons are supported. Each run writes `canonical_YEAR.csv` and
`model_YEAR.csv` per season, plus one `manifest.json` for that invocation.
It records UTC acquisition time, versions, requested seasons, validation counts
and CSV SHA-256 hashes. Identical source rows sort by season, week, game ID
and venue. Upstream revisions may change results. Use separate subdirectories
of the Git-ignored `output/` to retain earlier runs. If choosing another path
inside the repository, exclude it from Git too. A failed validation exits
nonzero before replacing any files. Older outputs may still exist.

**Use `--regular-season-input` only with prefiltered data.** The original
preparation cutoff excludes dates on or after January 13, 2024, including
the entire 2024 season. This opt-in skips that cutoff and trusts the supplied
CSV. The legacy schema has no season-type field. The default workflow retains
the original filter. Preparation alone performs no sampling.

### Source fields and checks

Both `load_schedules` and weekly `load_team_stats` must match on season,
week, game_id and team. Only schedule `game_type=REG` and team
`season_type=REG` rows enter the datasets.

| Canonical fields | nflverse source |
| --- | --- |
| season, week, game_id, date | Schedule season, week, game_id, gameday (ISO date) |
| team, opponent, venue, actual_points | Schedule home_team/home_score (Home) and away_team/away_score (Road), checked against team and opponent_team. LA and LAR both become Los Angeles Rams. |
| rushing_tds, passing_tds, def_tds, special_teams_tds, fumble_recovery_tds | Same weekly fields. Receiving touchdowns would double count passing touchdowns. |
| safeties | def_safeties |
| offensive_two_point_conversions | passing_2pt_conversions + rushing_2pt_conversions |
| defensive_two_point_conversions | def_2pt_made |
| extra_points, field_goals | pat_made, fg_made |

Each season must have 272 distinct games with two opposing teams and 544
matched records. For both 2023 and 2024, those records must cover all 32
recognized NFL teams after normalization. Each team must play exactly 17
games and appear at most once per regular-season week. Schedule errors
identify the season, affected teams and failed checks, including the week
for repeated appearances.

The schedule designations must agree with the road and home
codes in the nflverse game ID, including at neutral sites. Missing values,
invalid counts, duplicate or unmatched rows and score disagreements fail validation.
Both formats must yield six points per touchdown, two per safety or conversion,
one per extra point and three per field goal. A mismatch can indicate an
unsupported or overlapping event. Totals alone cannot reveal offsetting errors
or establish the play mechanism. The integration checks cover the 14 documented
2023 category discrepancies. See [research notes](research/DATA_VALIDATION.md)
for the prior play-by-play investigation.

The adapter formats dates as MM-DD-YYYY and maps actual_points, rushing_tds
and passing_tds to total_points, rush_td and pass_td. It sums defensive,
special-teams and fumble recovery touchdowns into defense_td. Only model
preparation adds defense_td to rush_td. Combining offensive and defensive
conversions in two_pointConv is a legacy limitation and implies no statistical
equivalence. Effects on fitted parameters and predictions remain untested.

The optional reference comparison uses `python research/reconcile_scores.py`
followed by `python research/compare_reference.py` with the local Mack CSV.
Keep Andrew Mack's original attribution and check applicable nflverse and
reference licensing terms before redistribution. Attribution alone does not
grant redistribution rights.
