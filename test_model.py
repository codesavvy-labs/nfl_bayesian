from unittest.mock import Mock
import pytest
import model
import numpy as np
import pandas as pd
from model import *


@pytest.fixture
def input_csv(tmp_path):
    rows = []
    for game in range(17):
        # Sixteen distinct pairs, then a rematch exactly at the cutoff.
        date = '01-06-2024' if game < 16 else '01-13-2024'
        for offset, venue in enumerate(('Home', 'Road')):
            touchdown = int(venue == 'Home' and game != 0)
            rows.append(dict(game_id=game, date=date, week=18 + game // 16,
                             team=f'Team{2 * (game % 16) + offset}', venue=venue,
                             total_points=7 * touchdown, rush_td=0, pass_td=0,
                             defense_td=touchdown, extra_points=touchdown,
                             safeties=0, two_pointConv=0, field_goals=0))
    path = tmp_path / 'synthetic.csv'
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def test_data(input_csv):
    g = prepare_data(input_csv) if input_csv is not None else prepare_data()
    d, t = stan_data(g)
    assert len(t)==32 and d['N']==len(g)
    assert g.date.max()<pd.Timestamp('2024-01-13')
    assert not g.duplicated(['date','home_team','away_team']).any()
    assert rankings(g).wins.sum()==(g.home_total_points!=g.away_total_points).sum()

def test_points():
    assert points(dict(zip(METRICS,[1,2,1,1,2,1])))==27

def test_simulation():
    p={'home_advantage':np.zeros(5),'p_extra_point':np.full(5,.9)}
    for m in METRICS:
        p['att_'+m]=np.zeros((5,2)); p['def_'+m]=np.zeros((5,2)); p[INTERCEPTS[m]]=np.zeros(5)
    a=simulate_matchup('A','B',p,['A','B'],200,42)
    b=simulate_matchup('A','B',p,['A','B'],200,42)
    pd.testing.assert_frame_equal(a,b)
    assert (a[['home_points','away_points']]>=0).all().all()
    assert np.isclose(calculate_metrics(a).iloc[:3].sum(),1)

def test_metrics():
    r=pd.DataFrame({'home_points':[21,14,7],'away_points':[14,21,7]})
    m=calculate_metrics(r); assert m.home_win_prob==1/3 and m.tie_prob==1/3 and m.full_game_total==35
    
def test_identical_teams():
    p = {
        'home_advantage': np.zeros(5),
        'p_extra_point': np.full(5, 0.9)
    }

    for m in METRICS:
        p['att_' + m] = np.zeros((5, 2))
        p['def_' + m] = np.zeros((5, 2))
        p[INTERCEPTS[m]] = np.zeros(5)

    results = simulate_matchup(
        'A', 'A', p, ['A', 'B'], 200, 42
    )

    assert len(results) == 200

@pytest.fixture
def posterior():
    params = {'home_advantage': np.linspace(0, .2, 5), 'p_extra_point': np.full(5, .9)}
    for metric in METRICS:
        params['att_' + metric] = np.arange(10).reshape(5, 2) / 20
        params['def_' + metric] = np.zeros((5, 2))
        params[INTERCEPTS[metric]] = np.zeros(5)
    params['p_attempts'] = np.ones((5, 2), dtype=np.float32)
    return params, ['B', 'A']


def test_round_trip(tmp_path, posterior):
    params, teams = posterior
    before = simulate_matchup('A', 'B', params, teams, 200, 42)
    path = tmp_path/'nested'/'samples'
    save_posterior(path, params, teams)
    loaded, names = load_posterior(path)
    assert names == teams
    assert loaded.keys() == params.keys()
    for key, values in params.items():
        assert loaded[key].dtype == values.dtype
        np.testing.assert_array_equal(loaded[key], values)
    pd.testing.assert_frame_equal(before, simulate_matchup('A', 'B', loaded, names, 200, 42))


def test_bad_files(tmp_path):
    path = tmp_path/'posterior.npz'
    with pytest.raises(FileNotFoundError, match='Posterior file not found'):
        load_posterior(path)
    path.write_bytes(b'broken')
    with pytest.raises(ValueError, match='Invalid posterior archive'):
        load_posterior(path)
    np.savez(path, teams=np.array(['A'], dtype=object))
    with pytest.raises(ValueError, match='allow_pickle=False'):
        load_posterior(path)


@pytest.mark.parametrize('key,value', [
    ('int_td_pass', None), ('teams', None), ('home_advantage', np.zeros((5, 1))),
    ('p_extra_point', np.ones(4)), ('att_pass_td', np.zeros((5, 3))),
    ('def_rush_td', np.zeros((4, 2))),
])
def test_invalid_parameters(tmp_path, posterior, key, value):
    params, teams = posterior
    arrays = dict(params, teams=teams)
    if value is None:
        del arrays[key]
    else:
        arrays[key] = value
    path = tmp_path/'invalid.npz'
    np.savez(path, **arrays)
    with pytest.raises(ValueError, match='Missing team' if key == 'teams' else key):
        load_posterior(path)


def test_simulate_only(tmp_path, posterior, monkeypatch, capsys):
    for name in ('prepare_data', 'fit_model', 'plot_model'):
        monkeypatch.setattr(model, name, Mock(side_effect=AssertionError(name)))
    path = tmp_path/'saved.npz'
    save_posterior(path, *posterior)
    out = tmp_path/'results'
    main(['--simulate-only', '--posterior', str(path), '--out', str(out),
          '--home', 'B', '--away', 'B', '--simulations', '100', '--simulation-seed', '7'])
    expected = simulate_matchup('B', 'B', *posterior, 100, 7)
    pd.testing.assert_frame_equal(pd.read_csv(out/'simulations.csv'), expected)
    assert 'home_win_prob' in capsys.readouterr().out
    assert {p.name for p in out.iterdir()} == {'metrics.csv', 'scores.png', 'simulations.csv'}


@pytest.mark.parametrize('fit_only', [True, False])
def test_fit_workflow(tmp_path, posterior, monkeypatch, fit_only, capsys, input_csv):
    params, teams = posterior
    fit = Mock()
    fit.stan_variables.return_value = params
    fit.diagnose.return_value = 'Diagnostics complete'
    fit.summary.return_value = pd.DataFrame({'mean': [1.]})
    sampler = Mock(return_value=(fit, teams))
    plot = Mock()
    monkeypatch.setattr(model, 'fit_model', sampler)
    monkeypatch.setattr(model, 'plot_model', plot)
    args = ['--out', str(tmp_path), '--fit-seed', '17', '--home', 'A', '--away', 'B',
            '--simulations', '50']
    if input_csv is not None:
        args.extend(["--data", str(input_csv)])
    if fit_only:
        args.append('--fit-only')
        monkeypatch.setattr(model, 'simulate_matchup', Mock(side_effect=AssertionError))
    main(args)
    assert sampler.call_args.kwargs['seed'] == 17
    plot.assert_called_once()
    assert 'Diagnostics complete' in capsys.readouterr().out
    assert (tmp_path/'posterior_summary.csv').exists()
    assert load_posterior(tmp_path/'posterior.npz')[1] == teams
    if fit_only:
        assert not (tmp_path/'simulations.csv').exists()
    else:
        pd.testing.assert_frame_equal(pd.read_csv(tmp_path/'simulations.csv'),
                                      simulate_matchup('A', 'B', params, teams, 50))


@pytest.mark.parametrize('flags', [
    ['--fit-only', '--simulate-only'], ['--prepare-only', '--fit-only'],
    ['--prepare-only', '--simulate-only'], ['--simulate-only', '--compare'],
    ['--prepare-only', '--compare'], ['--simulations', '0'],
])
def test_invalid_cli(tmp_path, flags, capsys):
    with pytest.raises(SystemExit) as error:
        main(['--out', str(tmp_path), *flags])
    assert error.value.code == 2
    assert flags[0] in capsys.readouterr().err


def test_invalid_matchup(posterior):
    with pytest.raises(ValueError, match='Unknown team: C'):
        simulate_matchup('A', 'C', *posterior)
    for count in (0, -1):
        with pytest.raises(ValueError, match='positive'):
            simulate_matchup('B', 'B', *posterior, count)
