# NFL Bayesian model — Chapter 17 Python port

Based on the supplied R implementation by Andrew Mack, Bayesian Sports Modeling in R, chapter 17. Keep attribution; verify redistribution rights before publishing the supplied data or derived source publicly.

## WSL Ubuntu setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -c 'import cmdstanpy; cmdstanpy.install_cmdstan(cores=4)'
pytest -q
python model.py --prepare-only
python model.py --draws 100 --warmup 100 --chains 2 --simulations 1000
python model.py --compare
```
CmdStan requires a C++ toolchain and make (Ubuntu: `sudo apt install build-essential python3-venv`). The short run is only a smoke test, not a reliable inference. The default main fit matches the original 4 chains, 5000 warmup and 10000 retained draws per chain. `--compare` enables the 12 additional distribution fits. Outputs go to output/. Use --home and --away for other matchups.

## Scope and known limitations

- Main Stan likelihood and priors preserved; updated legacy array declarations and Dirichlet literal syntax. Stan compilation and MCMC were not tested here because CmdStanPy/CmdStan are unavailable. Four Python tests passed; simulations tested using synthetic posterior draws only.
- The comparison models use explicit Normal(0,5) log-rate and Gamma(.01,.01) negative-binomial shape priors, not guaranteed identical to the version-dependent brms defaults. Compare before drawing conclusions.
- Original cutoff and defensive TD aggregation retained. The source uses final game scores/counts (including overtime) for training but treats simulated scores as regulation. No correction applied.
- Original simulation can produce more successful conversions than touchdowns; independent attempt draws and Poisson multipliers are retained deliberately for baseline fidelity. It also applies home advantage to safety/conversion simulation but not their fitting likelihoods, and draws independent posterior indices for the two teams. These should be investigated in a separate corrected model.
- Overtime is a rough historical approximation, not a rules-accurate simulation. Scaling and rounding can generate unrealistic point totals. Do not use as a current NFL overtime rules implementation.
- Positive-only log intercepts imply baseline rates >=1 even for rare scoring events; retained from source, needs posterior predictive checks.
- Team-strength plots use medians and 90% credible intervals rather than density ridges; random draws are vectorized and will not reproduce R's random sequence. The fair coin and 60% possession choice are collapsed to their equivalent marginal probability. Tie probability is calculated directly from final scores.
- Median margin is a model spread estimate, not necessarily a market-equivalent fair spread. No out-of-sample validation yet.
