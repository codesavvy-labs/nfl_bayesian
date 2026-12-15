from datetime import date, timedelta
import hashlib
import json

import polars as pl
import pytest

import historical_data as h
import model
from research.teams import TEAM_NAMES


def fixture_data(n=1, overrides=None, season=2024):
    games, stats = [], []
    teams = ['LA', 'DAL'] + [t for t in TEAM_NAMES if t not in ('LA', 'LAR', 'DAL')]
    if season == 2022:
        teams = ['CIN', 'BUF'] + [t for t in teams if t not in ('CIN', 'BUF')]
    for i in range(n):
        week = i // 16 + 1
        start = (i % 16) * 2
        home, away = teams[start:start+2]
        if overrides and i in overrides:
            week, home = overrides[i]
        key = dict(game_id=f'{season}_{week:02d}_{away}_{home}', season=season, week=week)
        games.append(dict(**key, game_type='REG', gameday=(date(season, 9, 8) + timedelta(weeks=week-1)).isoformat(),
                          home_team=home, away_team=away, home_score=42, away_score=0))
        for team, opponent in [(home, away), (away, home)]:
            counts = dict.fromkeys(h.COUNTS, int(team == home))
            stats.append(dict(**key, team='LAR' if team == 'LA' else team, opponent_team=opponent, season_type='REG', **counts))
    return games, stats


def transform(games, stats):
    return h.canonical_rows(pl.DataFrame(games), pl.DataFrame(stats), [2024])


def test_normalization():
    assert len(set(TEAM_NAMES.values())) == 32
    for code, name in TEAM_NAMES.items():
        assert h.normalize_team(code) == h.normalize_team(name) == name
    with pytest.raises(ValueError, match='New York'):
        h.normalize_team('New York')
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
    (lambda g,s: g[0].update(gameday='2024-02-30'), 'invalid date'),
    (lambda g,s: g[0].update(gameday='2023-09-01'), 'outside requested season'),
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


@pytest.mark.parametrize('args', [[], ['--seasons'], ['--seasons','2015'], ['--seasons','2026'],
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


def test_schedule_metadata():
    assert sorted(h.SEASONS) == list(range(2016, 2026))
    assert sum(rules.games for rules in h.SEASONS.values()) == 2_639
    assert sum(rules.team_records for rules in h.SEASONS.values()) == 5_278
    for year, rules in h.SEASONS.items():
        standard = 16 if year <= 2020 else 17
        assert (rules.year, rules.games_per_team, rules.max_week) == (year, standard, standard + 1)
        assert rules.games == (271 if year == 2022 else 16 * standard)
        assert rules.team_records == 2 * rules.games
        assert rules.exceptions == ({'Buffalo Bills': 16, 'Cincinnati Bengals': 16}
                                    if year == 2022 else {})
        assert sum(rules.exceptions.get(t, standard) for t in set(TEAM_NAMES.values())) == rules.team_records


@pytest.mark.parametrize('alias,code', [
    ('SD', 'LAC'), ('San Diego Chargers', 'LAC'), ('OAK', 'LV'), ('Oakland Raiders', 'LV'),
    ('Washington Football Team', 'WAS'), ('Washington Redskins', 'WAS')])
def test_franchise_continuity(alias, code):
    assert h.normalize_team(alias) == TEAM_NAMES[code]


def test_historical_ids():
    games, stats = fixture_data(season=2016)
    for row in games + stats:
        row['game_id'] = '2016_01_SD_OAK'
    games[0].update(home_team='OAK', away_team='SD')
    stats[0].update(team='LV', opponent_team='LAC')
    stats[1].update(team='LAC', opponent_team='LV')
    rows = h.canonical_rows(pl.DataFrame(games), pl.DataFrame(stats), [2016])
    assert [r['team'] for r in rows] == [TEAM_NAMES['LV'], TEAM_NAMES['LAC']]


@pytest.mark.parametrize('present,partial', [(False, False), (False, True), (True, False), (True, True)])
def test_cancellation(tmp_path, monkeypatch, present, partial):
    games, stats = fixture_data(272, season=2022)
    if present:
        games[256].update(home_score=None, away_score=None, gameday='2023-01-02')
    else:
        games.pop(256)
    if partial:
        stats[512]['pat_made'] = None
    else:
        del stats[512:514]
    monkeypatch.setattr(h, 'acquire', lambda seasons: (pl.DataFrame(games), pl.DataFrame(stats)))
    report = h.generate([2022], tmp_path)['seasons'][2022]
    assert report['games'] == 271 and report['team_records'] == 542
    exclusion, = report['canceled_games']
    assert exclusion['schedule_present'] is present
    assert exclusion['reason'] and exclusion['game_id'] == '2022_17_BUF_CIN'
    excluded = exclusion['excluded_partial_statistics']
    assert set(excluded) == ({'Buffalo Bills', 'Cincinnati Bengals'} if partial else set())
    if partial:
        assert excluded['Cincinnati Bengals']['pat_made'] is None
    for path in tmp_path.glob('*.csv'):
        assert exclusion['game_id'] not in path.read_text()


@pytest.mark.parametrize('change,match', [
    (lambda g,s: g.update(home_score=0), 'no final scores'),
    (lambda g,s: g.update(home_score=7, away_score=3), 'no final scores'),
    (lambda g,s: g.update(away_team='KC'), 'team mismatch'),
    (lambda g,s: s.update(team='KC'), 'team mismatch'),
    (lambda g,s: s.update(opponent_team=s['team']), 'team mismatch'),
    (lambda g,s: s.update(week=18), 'week mismatch'),
    (lambda g,s: g.update(game_id='2022_17_KC_CIN'), 'Missing home_score'),
])
def test_invalid_cancellation(change, match):
    games, stats = fixture_data(257, season=2022)
    game, stat = games[-1], stats[-1]
    game.update(home_score=None, away_score=None)
    change(game, stat)
    with pytest.raises(ValueError, match=match):
        h.canonical_rows(pl.DataFrame([game]), pl.DataFrame([stat]), [2022])


def test_old_schedule_week_limit():
    games, stats = fixture_data(1, {0: (18, 'LA')}, season=2020)
    with pytest.raises(ValueError, match='Invalid week'):
        h.canonical_rows(pl.DataFrame(games), pl.DataFrame(stats), [2020])


def test_multiple_eras_staging(tmp_path, monkeypatch):
    games, stats = fixture_data(256, season=2016)
    later, weekly = fixture_data(272, season=2025)
    games.extend(later)
    stats.extend(weekly)
    monkeypatch.setattr(h, 'acquire', lambda seasons: (pl.DataFrame(games), pl.DataFrame(stats)))
    h.main(['--seasons', '2016', '2025', '--out', str(tmp_path)])
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    assert len(before) == 5
    assert len(before['canonical_2016.csv'].splitlines()) == 513
    games[0]['gameday'] = '2016-09-09'
    games.pop()
    del stats[-2:]
    with pytest.raises(ValueError, match='2025: expected 272'):
        h.generate([2016, 2025], tmp_path)
    assert before == {p.name: p.read_bytes() for p in tmp_path.iterdir()}


def test_wrong_2022_short_schedule():
    # Give Buffalo a 17th game in place of Arizona, preserving league totals.
    games, stats = fixture_data(272, {258: (17, 'BUF')}, season=2022)
    games.pop(256)
    del stats[512:514]
    rows = h.canonical_rows(pl.DataFrame(games), pl.DataFrame(stats), [2022])
    assert len(rows) == 542
    with pytest.raises(ValueError) as error:
        h.validate_team_schedules(2022, rows)
    assert 'Buffalo Bills expected 16 games, got 17' in str(error.value)
    assert 'Arizona Cardinals expected 17 games, got 16' in str(error.value)
