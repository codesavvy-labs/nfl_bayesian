import hashlib
import json

import polars as pl
import pytest

import historical_data as h
import model
from research.teams import TEAM_NAMES


def fixture_data(n=1, overrides=None):
    games, stats = [], []
    teams = ['LA', 'DAL'] + [t for t in TEAM_NAMES if t not in ('LA', 'LAR', 'DAL')]
    for i in range(n):
        week = i // 16 + 1
        start = (i % 16) * 2
        home, away = teams[start:start+2]
        if overrides and i in overrides:
            week, home = overrides[i]
        key = dict(game_id=f'2024_{week:02d}_{away}_{home}', season=2024, week=week)
        games.append(dict(**key, game_type='REG', gameday='2024-09-08',
                          home_team=home, away_team=away, home_score=42, away_score=0))
        for team, opponent in [(home, away), (away, home)]:
            counts = dict.fromkeys(h.COUNTS, int(team == home))
            stats.append(dict(**key, team='LAR' if team == 'LA' else team, opponent_team=opponent, season_type='REG', **counts))
    return games, stats


def transform(games, stats):
    return h.canonical_rows(pl.DataFrame(games), pl.DataFrame(stats), [2024])


def test_normalization():
    for name in ('LA', 'LAR', 'Los Angeles Rams'):
        assert h.normalize_team(name) == 'Los Angeles Rams'
    with pytest.raises(ValueError, match='XYZ'):
        h.normalize_team('XYZ')


def test_scoring_and_adapter():
    home, away = transform(*fixture_data())
    assert home['team'] == away['opponent'] == 'Los Angeles Rams'
    assert home['opponent'] == away['team'] == 'Dallas Cowboys'
    assert home['offensive_two_point_conversions'] == 2
    assert home['defensive_two_point_conversions'] == 1
    assert h.model_row(home) == dict(game_id='2024_01_DAL_LA', date='09-08-2024', week=1,
        team='Los Angeles Rams', venue='Home', total_points=42, rush_td=1, pass_td=1,
        safeties=1, two_pointConv=3, extra_points=1, field_goals=1, defense_td=3)
    assert h.model_row(away)['venue'] == 'Road'
    with pytest.raises(ValueError, match='reconstructed'):
        h.model_row(dict(home, actual_points=41))


@pytest.mark.parametrize('field,points', [
    ('rushing_tds', 6), ('passing_tds', 6), ('def_tds', 6), ('special_teams_tds', 6),
    ('fumble_recovery_tds', 6), ('def_safeties', 2), ('passing_2pt_conversions', 2),
    ('rushing_2pt_conversions', 2), ('def_2pt_made', 2), ('fg_made', 3), ('pat_made', 1),
])
def test_isolated_scoring(field, points):
    games, stats = fixture_data()
    games[0]['away_score'] = points
    stats[1][field] = 1
    away = transform(games, stats)[1]
    assert h.model_row(away)['total_points'] == points


@pytest.mark.parametrize('change,message', [
    (lambda g,s: g[0].pop('home_score'), 'missing columns'),
    (lambda g,s: [r.pop('pat_made') for r in s], 'missing columns'),
    (lambda g,s: s[0].update(fg_made=None), 'Missing fg_made'),
    (lambda g,s: s[0].update(def_tds=-1), 'nonnegative integer'),
    (lambda g,s: s[0].update(def_tds=0.5), 'nonnegative integer'),
    (lambda g,s: s.append(dict(s[0], team='LA')), 'Duplicate team'),
    (lambda g,s: g.append(g[0]), 'Duplicate scheduled'),
    (lambda g,s: s.pop(), 'Missing statistics'),
    (lambda g,s: s.append(dict(s[0], game_id='extra')), 'Unmatched'),
    (lambda g,s: s[0].update(opponent_team='KC'), 'opponent'),
    (lambda g,s: g[0].update(home_team='DAL'), 'opposing teams'),
    (lambda g,s: g[0].update(home_team='DAL', away_team='LA'), 'venue'),
    (lambda g,s: s[0].update(week=2), 'week'),
    (lambda g,s: g[0].update(season=2023), 'Unexpected season'),
    (lambda g,s: s[0].update(def_tds=2), 'overlapping'),
    (lambda g,s: g[0].update(home_score=43), 'unsupported'),
])
def test_invalid_sources(change, message):
    games, stats = fixture_data()
    change(games, stats)
    with pytest.raises(ValueError, match=message):
        transform(games, stats)


def test_regular_only():
    games, stats = fixture_data(2)
    games[1]['game_type'] = 'WC'
    for row in stats[2:]:
        row['season_type'] = 'POST'
    assert transform(games, stats) == transform(*fixture_data())


@pytest.mark.parametrize('overrides, failures', [
    # Replace the Rams in all 17 weeks.
    ({16*i: (i+1, 'ARI') for i in range(17)},
     ['expected 32 distinct teams, got 31', 'Los Angeles Rams missing']),
    # Arizona plays in week 18 instead of taking a bye. No duplicate team-weeks.
    ({0: (18, 'ARI')},
     ['Los Angeles Rams expected 17 games, got 16', 'Arizona Cardinals expected 17 games, got 18']),
    # Swap home teams across weeks, keeping every team at 17 games.
    ({0: (1, 'ARI'), 17: (2, 'LA')},
     ['Arizona Cardinals scheduled 2 times in week 1', 'Los Angeles Rams scheduled 2 times in week 2']),
])
def test_invalid_schedule_with_complete_totals(tmp_path, monkeypatch, overrides, failures):
    games, stats = fixture_data(272, overrides)
    rows = transform(games, stats)
    assert len(rows) == 544
    assert len({row['game_id'] for row in rows}) == 272
    monkeypatch.setattr(h, 'acquire', lambda seasons: (pl.DataFrame(games), pl.DataFrame(stats)))
    with pytest.raises(ValueError, match='^2024:') as exc:
        h.generate([2024], tmp_path)
    for failure in failures:
        assert failure in str(exc.value)


def test_generation(tmp_path, monkeypatch):
    games, stats = fixture_data(272)
    monkeypatch.setattr(h, 'acquire', lambda seasons: (pl.DataFrame(games), pl.DataFrame(stats)))
    h.main(['--seasons', '2024', '--out', str(tmp_path)])
    manifest = json.loads((tmp_path/'manifest.json').read_text())
    assert manifest['requested_seasons'] == [2024]
    assert manifest['seasons']['2024']['model_score_matches'] == 544
    assert manifest['versions']['nflreadpy'] and manifest['acquired_utc']
    assert set(manifest['sha256']) == {'canonical_2024.csv', 'model_2024.csv'}
    games.reverse()
    stats.reverse()
    h.generate([2024], tmp_path)
    for name, digest in manifest['sha256'].items():
        assert hashlib.sha256((tmp_path/name).read_bytes()).hexdigest() == digest
    path = tmp_path/'model_2024.csv'
    assert model.prepare_data(path).empty
    prepared = model.prepare_data(path, regular_season_input=True)
    assert len(prepared) == 272
    assert prepared.home_rush_td.eq(4).all()
    assert prepared.home_estimated_points.eq(42).all()


@pytest.mark.parametrize('args', [[], ['--seasons'], ['--seasons','2022'],
                                  ['--seasons','2024','2024'], ['--seasons','bad']])
def test_invalid_cli(args):
    with pytest.raises(SystemExit) as error:
        h.main(args)
    assert error.value.code == 2


def test_incomplete_season(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(h, 'acquire', lambda seasons: tuple(map(pl.DataFrame, fixture_data())))
    with pytest.raises(SystemExit) as error:
        h.main(['--seasons', '2024', '--out', str(tmp_path)])
    assert error.value.code == 2
    assert 'expected 272' in capsys.readouterr().err
    assert not list(tmp_path.iterdir())
