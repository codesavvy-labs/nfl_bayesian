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
