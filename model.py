"""Python port of Andrew Mack, Bayesian Sports Modeling in R, chapter 17."""
from pathlib import Path
import argparse
from zipfile import BadZipFile
import zlib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
METRICS = ('rush_td','pass_td','safeties','two_pointConv','extra_points','field_goals')
INTERCEPTS = dict(zip(METRICS, ('int_td_rush','int_td_pass','int_safety','int_two_pointConv','int_extra_point','int_field_goal')))

def prepare_data(path=ROOT/'NFL_dataRaw.csv', *, regular_season_input=False):
    data = pd.read_csv(path)
    data['date'] = pd.to_datetime(data.date, format='%m-%d-%Y')
    keys = ['game_id','date']
    games = data[data.venue=='Home'].merge(data[data.venue=='Road'], on=keys, suffixes=('_home','_away'), validate='one_to_one')
    if not regular_season_input:
        games = games[games.date < '2024-01-13'].copy()
    out = games[['date']].copy()
    out['week'] = games.week_home
    for side in ('home','away'):
        for col in ('team','total_points','defense_td',*METRICS):
            out[f'{side}_{col}'] = games[f'{col}_{side}']
        out[f'{side}_rush_td'] += out[f'{side}_defense_td']
        out[f'{side}_touchdowns'] = out[f'{side}_rush_td'] + out[f'{side}_pass_td']
        out[f'{side}_estimated_points'] = points(out.rename(columns={f'{side}_{m}':m for m in METRICS}))
    return out.reset_index(drop=True)

def points(scores):
    return sum(scores[m]*w for m,w in zip(METRICS,(6,6,2,2,1,3)))

def rankings(games):
    frames=[]
    for side,opp in [('home','away'),('away','home')]:
        mov=games[f'{side}_total_points']-games[f'{opp}_total_points']
        frames.append(pd.DataFrame({'team':games[f'{side}_team'],'mov':mov,'win':mov>0}))
    return pd.concat(frames).groupby('team').agg(mov=('mov','mean'),wins=('win','sum')).sort_values('mov',ascending=False)

def stan_data(games):
    teams=list(pd.unique(pd.concat([games.home_team,games.away_team])))
    ids={t:i+1 for i,t in enumerate(teams)}
    d={'N':len(games),'T':len(teams)}
    for side in ('home','away'):
        d[f'{side}_team']=games[f'{side}_team'].map(ids).tolist()
        for m in (*METRICS,'touchdowns'):
            d[f'{side}_{m}']=games[f'{side}_{m}'].astype(int).tolist()
    return d,teams

def fit_model(games, draws=10000, warmup=5000, chains=4, seed=1):
    from cmdstanpy import CmdStanModel
    d,teams=stan_data(games)
    fit=CmdStanModel(stan_file=str(ROOT/'nfl.stan')).sample(data=d, chains=chains, parallel_chains=chains, iter_sampling=draws, iter_warmup=warmup, seed=seed, max_treedepth=12)
    return fit,teams

def compare_distributions(games, draws=1000, warmup=1000, chains=4, seed=1):
    from cmdstanpy import CmdStanModel
    import arviz as az
    models={k:CmdStanModel(stan_file=str(ROOT/f'{k}.stan')) for k in ('poisson','nbinom')}
    results={}
    for m in METRICS:
        y=pd.concat([games[f'home_{m}'],games[f'away_{m}']]).astype(int).tolist()
        fits={k:az.from_cmdstanpy(posterior=model.sample(data={'N':len(y),'y':y},chains=chains,parallel_chains=chains,iter_sampling=draws,iter_warmup=warmup,seed=seed),log_likelihood='log_lik') for k,model in models.items()}
        results[m]=az.compare(fits,ic='loo')
    return results

def validate_posterior(params, teams):
    if (teams.ndim != 1 or not teams.size or teams.dtype.kind != 'U'
            or any(not name.strip() for name in teams) or len(set(teams)) != len(teams)):
        raise ValueError('Expected a nonempty vector of unique team names')

    vectors = ('home_advantage', 'p_extra_point', *INTERCEPTS.values())
    matrices = [prefix + metric for metric in METRICS for prefix in ('att_', 'def_')]
    missing = [name for name in (*vectors, *matrices) if name not in params]
    if missing:
        raise ValueError('Missing posterior parameters: ' + ', '.join(missing))

    draws = params['home_advantage'].size
    for name in (*vectors, *matrices):
        values = params[name]
        expected = (draws,) if name in vectors else (draws, len(teams))
        if not draws or values.shape != expected:
            raise ValueError(f'Invalid dimensions for {name}: got {values.shape}, '
                             f'expected {expected} with at least one draw')
        if values.dtype.kind not in 'fiu' or not np.isfinite(values).all():
            raise ValueError(f'Expected finite numeric samples for {name}')
    p = params['p_extra_point']
    if ((p < 0) | (p > 1)).any():
        raise ValueError('p_extra_point must be between 0 and 1')


def save_posterior(path, params, teams):
    path = Path(path)
    names = np.asarray(teams)
    validate_posterior(params, names)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('wb') as stream:
        np.savez_compressed(stream, teams=names, **params)


def load_posterior(path):
    try:
        with Path(path).open('rb') as stream:
            archive = np.load(stream, allow_pickle=False)
            if not isinstance(archive, np.lib.npyio.NpzFile):
                raise ValueError('Expected a NumPy .npz archive')
            with archive:
                if 'teams' not in archive.files:
                    raise ValueError('Missing team names')
                names = archive['teams']
                params = {key: archive[key] for key in archive.files if key != 'teams'}
        validate_posterior(params, names)
    except FileNotFoundError as exc:
        raise FileNotFoundError(f'Posterior file not found: {path}') from exc
    except (BadZipFile, zlib.error, EOFError, OSError, ValueError, KeyError) as exc:
        raise ValueError(f'Invalid posterior archive {path}: {exc}') from exc
    return params, names.tolist()


def simulate_scores(rng, att, defense, advantage, intercept):
    log_mean=att+defense+advantage+intercept+1e-6
    log_mean=np.where(np.isfinite(log_mean),log_mean,0.)
    with np.errstate(over='ignore'):
        rate=np.exp(log_mean)
    return rng.poisson(np.where(np.isfinite(rate),rate,.1))

def simulate_side(home, home_id, away_id, params, rng, n):
    # IDs here are zero-based, unlike Stan data.
    idx=rng.integers(len(params['home_advantage']),size=n)
    team,opp=(home_id,away_id) if home else (away_id,home_id)
    adv=params['home_advantage'][idx] if home else 0.
    def draw(m):
        return simulate_scores(rng,params['att_'+m][idx,team],params['def_'+m][idx,opp],adv,params[INTERCEPTS[m]][idx])
    s={m:draw(m) for m in ('rush_td','pass_td','safeties','field_goals')}
    td=s['rush_td']+s['pass_td']
    p=params['p_extra_point'][idx]
    # Preserve the original independent attempt draws and Poisson multipliers.
    s['extra_points']=rng.binomial(td,p)*draw('extra_points')
    s['two_pointConv']=rng.binomial(td,1-p)*draw('two_pointConv')
    return pd.DataFrame(s)

def simulate_home_scores(home_id,away_id,params,rng,n=10000):
    return simulate_side(True,home_id,away_id,params,rng,n)

def simulate_away_scores(home_id,away_id,params,rng,n=10000):
    return simulate_side(False,home_id,away_id,params,rng,n)

def simulate_overtime(home_id,away_id,params,rng):
    first_home=rng.random()<.5  # equivalent marginal probability to fair coin + 60% choice
    def possession(home):
        s=simulate_side(home,home_id,away_id,params,rng,1).iloc[0]
        return int(np.rint(.166*(6*(s.rush_td+s.pass_td)+3*s.field_goals)))
    first=possession(first_home)
    second=0 if first>=6 else possession(not first_home)
    h,a=(first,second) if first_home else (second,first)
    return h,a,'home_win' if h>a else 'away_win' if a>h else 'tie'

def simulate_matchup(home,away,params,teams,n=10000,seed=1):
    if n < 1:
        raise ValueError('Simulation count must be positive')
    for team in (home, away):
        if team not in teams:
            raise ValueError(f'Unknown team: {team}')
    rng=np.random.default_rng(seed)
    h,a=teams.index(home),teams.index(away)
    hp=points(simulate_home_scores(h,a,params,rng,n)).to_numpy(copy=True)
    ap=points(simulate_away_scores(h,a,params,rng,n)).to_numpy(copy=True)
    ot=np.full(n,'none',dtype='U8')
    for i in np.flatnonzero(hp==ap):
        x,y,ot[i]=simulate_overtime(h,a,params,rng)
        hp[i]+=x; ap[i]+=y
    return pd.DataFrame({'home_points':hp,'away_points':ap,'ot_outcomes':ot})

def calculate_metrics(results):
    h,a=results.home_points,results.away_points
    return pd.Series(dict(home_win_prob=(h>a).mean(),away_win_prob=(a>h).mean(),tie_prob=(h==a).mean(),home_team_total=h.median(),away_team_total=a.median(),full_game_total=(h+a).median(),home_spread=-(h-a).median(),away_spread=(h-a).median()))

def plot_model(games,fit,teams,params,out):
    import matplotlib.pyplot as plt
    import arviz as az
    rankings(games).mov.sort_values().plot.barh(figsize=(8,10)); plt.tight_layout(); plt.savefig(out/'rankings.png'); plt.close()
    az.plot_trace(az.from_cmdstanpy(posterior=fit),var_names=['int_td_pass','int_td_rush','int_extra_point','int_safety']); plt.tight_layout(); plt.savefig(out/'trace.png'); plt.close('all')
    for m in METRICS:
        v=params['att_'+m]-params['def_'+m]
        q=np.quantile(v,[.05,.5,.95],axis=0)
        fig,ax=plt.subplots(figsize=(8,10)); ax.errorbar(q[1],teams,xerr=[q[1]-q[0],q[2]-q[1]],fmt='o'); ax.axvline(0,linestyle='--'); ax.set_title(m+' strength (90% credible interval)'); fig.tight_layout(); fig.savefig(out/f'{m}.png'); plt.close(fig)

def plot_simulation(results,home,away,out):
    import matplotlib.pyplot as plt
    bins=np.arange(max(results.home_points.max(),results.away_points.max())+2)-.5
    plt.hist(results.home_points,bins=bins,alpha=.5,label=home); plt.hist(results.away_points,bins=bins,alpha=.5,label=away); plt.legend(); plt.xlabel('Points'); plt.ylabel('Frequency'); plt.savefig(out/'scores.png'); plt.close()

def run_fit(args, posterior):
    games = prepare_data(args.data, regular_season_input=args.regular_season_input)
    games.to_csv(args.out/'games.csv', index=False)
    table = rankings(games)
    table.to_csv(args.out/'rankings.csv')
    print(f'{len(games)} games')
    print(table)
    if args.prepare_only:
        return
    if args.compare:
        comparisons = compare_distributions(games, chains=args.chains, seed=args.fit_seed)
        for metric, table in comparisons.items():
            print(metric, table)
            table.to_csv(args.out/f'loo_{metric}.csv')

    fit, teams = fit_model(games, args.draws, args.warmup, args.chains, seed=args.fit_seed)
    print(fit.diagnose())
    fit.summary().to_csv(args.out/'posterior_summary.csv')
    params = fit.stan_variables()
    save_posterior(posterior, params, teams)
    plot_model(games, fit, teams, params, args.out)
    return params, teams


def main(argv=None):
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--prepare-only', action='store_true')
    modes.add_argument('--fit-only', action='store_true')
    modes.add_argument('--simulate-only', action='store_true')
    parser.add_argument('--compare', action='store_true')
    parser.add_argument('--regular-season-input', action='store_true',
                        help='Trust a prefiltered regular-season CSV and skip the original date cutoff')
    parser.add_argument('--data', type=Path, default=ROOT/'NFL_dataRaw.csv')
    parser.add_argument('--draws', type=int, default=10000)
    parser.add_argument('--warmup', type=int, default=5000)
    parser.add_argument('--chains', type=int, default=4)
    parser.add_argument('--fit-seed', type=int, default=1)
    parser.add_argument('--simulation-seed', type=int, default=1)
    parser.add_argument('--simulations', type=int, default=10000)
    parser.add_argument('--home', default='Dallas Cowboys')
    parser.add_argument('--away', default='Carolina Panthers')
    parser.add_argument('--out', type=Path, default=ROOT/'output')
    parser.add_argument('--posterior', type=Path)
    args = parser.parse_args(argv)
    if args.compare and (args.prepare_only or args.simulate_only):
        parser.error('--compare requires fitting and conflicts with --prepare-only or --simulate-only')
    if args.simulations < 1:
        parser.error('--simulations must be positive')

    posterior = args.posterior or args.out/'posterior.npz'
    args.out.mkdir(parents=True, exist_ok=True)
    try:
        if args.simulate_only:
            params, teams = load_posterior(posterior)
        else:
            fitted = run_fit(args, posterior)
            if args.prepare_only or args.fit_only:
                return
            params, teams = fitted
        results = simulate_matchup(args.home, args.away, params, teams,
                                   args.simulations, seed=args.simulation_seed)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    results.to_csv(args.out/'simulations.csv', index=False)
    metrics = calculate_metrics(results)
    print(metrics)
    metrics.to_csv(args.out/'metrics.csv')
    plot_simulation(results, args.home, args.away, args.out)


if __name__ == '__main__':
    main()
