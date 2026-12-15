# NFL Bayesian model — Chapter 17 Python port

This Python port builds on Andrew Mack's methodology and R implementation in
[*Bayesian Sports Models in R: A Bayesian Primer*](https://books.google.com/books/about/Bayesian_Sports_Models_in_R.html?id=2FPq0AEACAAJ)
(2024), Chapter 17, NFL Log-Linear Poisson Model.

Thomas Haley's Python implementation and the included Stan code are available
under the [MIT License](LICENSE). On December 14, 2026, Andrew Mack authorized
publication on GitHub and confirmed in a follow-up email that his permission
included the Chapter 17 Stan source and the choice of open-source license.
See [Acknowledgments](ACKNOWLEDGMENTS.md) and the
[publication report](PUBLICATION_REPORT.md) for scope and provenance.

Dependencies retain their own licenses. The MIT license does not cover the
book or datasets. Do not distribute the original reference dataset. Check
the applicable nflverse and upstream data terms before sharing generated data.

## Public quick start (Ubuntu or WSL, Bash)

Run from the project root. Python 3.12 and CmdStan 2.40.0 were used for
verification. Installation and uncached nflverse downloads need internet access.
Skip the CmdStan installation if already installed. Only fitting needs CmdStan.

```bash
sudo apt install build-essential python3-venv
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -c 'import cmdstanpy as cs; cs.install_cmdstan(version="2.40.0", cores=2); print(cs.cmdstan_path())'

python historical_data.py --seasons 2016 2017 2018 2019 2020 2021 2022 2023 2024 2025 --out output/historical
python -m pytest -q
python -m pytest -q historical_integration.py

# The generated 2024 CSV already contains only regular-season games.
python model.py --prepare-only --regular-season-input --data output/historical/model_2024.csv --out output/prepared_2024

# Smoke test only. Fit prepares its own input from the same CSV.
python model.py --fit-only --regular-season-input --data output/historical/model_2024.csv --out output/smoke --chains 2 --warmup 100 --draws 100
python model.py --simulate-only --out output/smoke --home "Dallas Cowboys" --away "Carolina Panthers" --simulations 1000
```

The default tests run offline without data files or sampling. The separate
integration suite reads all ten generated seasons. For the 2024 example, expect 272 prepared games
and 32 teams. Simulation loads `output/smoke/posterior.npz` and writes results
alongside it. Use the smoke run only to check execution.

### Full fit and posterior reuse

For inference, run the longer default fit and inspect diagnostics before
interpreting results. Use a separate output directory to keep the smoke run.

```bash
python model.py --fit-only --regular-season-input --data output/historical/model_2024.csv --out output/full --fit-seed 1
python model.py --simulate-only --posterior output/full/posterior.npz --out output/rematch \
    --home "Carolina Panthers" --away "Dallas Cowboys" --simulations 10000 --simulation-seed 42
```

### Optional reference regressions

If you already have Andrew Mack's original `NFL_dataRaw.csv`, keep it private
in the ignored project-root location and run `python -m pytest -q reference_regression.py`.
This exercises default data preparation and both mocked fit workflows.
Omitting `--data` during preparation or fitting selects this legacy input.
See [VALIDATION.md](VALIDATION.md) for the completed reference comparisons
and [historical research](research/DATA_VALIDATION.md) for scoring checks.
Backtesting and additional predictive variables are planned research.

## Execution modes

By default, files go to `output/`. Use `--out` to select another directory. Each run replaces files with the same names, so use separate directories to keep multiple predictions.

The default fit uses four chains with 5,000 warmup and 10,000 retained draws per chain. Fitting prints diagnostics and writes the prepared tables, posterior summary, rankings, trace and team-strength plots. The archive stores posterior draws and team names in model order. `--posterior PATH` overrides `<out>/posterior.npz` for both saving and loading.

Simulation prints prediction metrics and writes `simulations.csv`, `metrics.csv` and `scores.png`. Use exact team names from the fit. Both sides may use the same team. The default is 10,000 simulations. Both seeds default to 1. Reuse the same archive, matchup, count and simulation seed to reproduce a prediction.

Choose at most one of `--prepare-only`, `--fit-only` and `--simulate-only`. With none selected, the model fits and then simulates. `--compare` works with the combined workflow or `--fit-only` and uses the fit seed for 12 additional distribution fits.

## Scope and known limitations

- Main Stan likelihood and priors preserved; updated legacy array declarations and Dirichlet literal syntax. Unit tests use synthetic posterior draws and do not run MCMC.
- The comparison models use explicit Normal(0,5) log-rate and Gamma(.01,.01) negative-binomial shape priors, not guaranteed identical to the version-dependent brms defaults. Compare before drawing conclusions.
- Original cutoff and defensive TD aggregation retained. The source uses final game scores/counts (including overtime) for training but treats simulated scores as regulation. No correction applied.
- Original simulation can produce more successful conversions than touchdowns; independent attempt draws and Poisson multipliers are retained deliberately for baseline fidelity. It also applies home advantage to safety/conversion simulation but not their fitting likelihoods, and draws independent posterior indices for the two teams. These should be investigated in a separate corrected model.
- Overtime is a rough historical approximation, not a rules-accurate simulation. Scaling and rounding can generate unrealistic point totals. Do not use as a current NFL overtime rules implementation.
- Positive-only log intercepts imply baseline rates >=1 even for rare scoring events; retained from source, needs posterior predictive checks.
- Team-strength plots use medians and 90% credible intervals rather than density ridges; random draws are vectorized and will not reproduce R's random sequence. The fair coin and 60% possession choice are collapsed to their equivalent marginal probability. Tie probability is calculated directly from final scores.
- Median margin is a model spread estimate, not necessarily a market-equivalent fair spread. No out-of-sample validation yet.

## Historical regular-season data (Specifications 002 and 004)

Use the virtual environment from the quick start.
Generation uses nflverse via nflreadpy and Polars. It needs network access for
uncached downloads. It does not read the Mack CSV or require CmdStan or PyArrow.

```bash
python historical_data.py --help
python historical_data.py --seasons 2016 2017 2018 2019 2020 2021 2022 2023 2024 2025 --out output/historical
python -m pytest -q                        # offline suite
python -m pytest -q historical_integration.py  # checks all ten generated seasons in output/historical
python model.py --prepare-only --regular-season-input --data output/historical/model_2024.csv --out output/prepared_2024
```

Select any subset of 2016–2025 once each, for example `--seasons 2016 2022`.
The integration suite requires all ten seasons from one run. Set
`HISTORICAL_OUT` to test a different output directory. Each run writes `canonical_YEAR.csv` and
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

| Seasons | Games per season | Team records | Games per team | Last week |
| --- | ---: | ---: | --- | ---: |
| 2016–2020 | 256 | 512 | 16 | 17 |
| 2021, 2023–2025 | 272 | 544 | 17 | 18 |
| 2022 | 271 | 542 | 17 except Buffalo and Cincinnati (16) | 18 |

Every completed game requires two opposing teams. All 32 franchises must
appear each season, each at most once per week. The manifest records
expected counts, week limits, exceptions and canceled games. Only
`2022_17_BUF_CIN` may be absent or listed with both scores null. Its
participants and week must match. Any partial weekly rows are logged by
team with their scoring fields and excluded even if the schedule omits the game.
See [historical validation](research/DATA_VALIDATION.md) for franchise aliases.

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
