"""Run explicitly with pytest after generating all ten historical seasons."""
import hashlib
import json
import os
from pathlib import Path

import pandas as pd
import pytest

from historical_data import normalize_team
from research.teams import TEAM_NAMES
import model

OUT = Path(os.getenv('HISTORICAL_OUT', 'output/historical'))


def test_combined_manifest():
    manifest = json.loads((OUT/'manifest.json').read_text())
    seasons = manifest['seasons']
    assert sorted(manifest['requested_seasons']) == list(range(2016, 2026))
    assert set(seasons) == set(map(str, manifest['requested_seasons']))
    assert set(manifest['sha256']) == {f'{kind}_{year}.csv' for year in seasons
                                       for kind in ('canonical', 'model')}
    assert sum(s['games'] for s in seasons.values()) == 2639
    assert sum(s['team_records'] for s in seasons.values()) == 5278


@pytest.mark.parametrize('season', range(2016, 2026))
def test_generated_season(season):
    manifest = json.loads((OUT/'manifest.json').read_text())
    canonical = OUT/f'canonical_{season}.csv'
    legacy = OUT/f'model_{season}.csv'
    for path in (canonical, legacy):
        assert hashlib.sha256(path.read_bytes()).hexdigest() == manifest['sha256'][path.name]
    rows = pd.read_csv(canonical)
    assert list(rows) == (
        'season week game_id date team opponent venue actual_points rushing_tds passing_tds '
        'def_tds special_teams_tds fumble_recovery_tds safeties offensive_two_point_conversions '
        'defensive_two_point_conversions extra_points field_goals').split()
    assert not rows.isna().any().any()
    assert rows.season.eq(season).all()
    standard = 16 if season <= 2020 else 17
    expected = standard * 16 - int(season == 2022)
    summary = manifest['seasons'][str(season)]
    assert len(rows) == summary['expected_team_records'] == expected * 2
    assert rows.game_id.nunique() == summary['expected_games'] == expected
    assert summary['games'] == expected
    assert summary['validation'] == 'passed'
    for key in ('team_records', 'schedule_matches', 'canonical_score_matches', 'model_score_matches'):
        assert summary[key] == len(rows)
    assert (summary['games_per_team'], summary['max_week']) == (standard, standard + 1)
    if season == 2022:
        assert summary['schedule_exceptions'] == {'Buffalo Bills': 16, 'Cincinnati Bengals': 16}
        exclusion, = summary['canceled_games']
        assert exclusion['game_id'] == '2022_17_BUF_CIN' and exclusion['reason']
        assert isinstance(exclusion['schedule_present'], bool)
        assert set(exclusion['excluded_partial_statistics']) <= set(summary['schedule_exceptions'])
    else:
        assert not summary['schedule_exceptions'] and not summary['canceled_games']
    assert rows.week.between(1, standard + 1).all()
    assert '2022_17_BUF_CIN' not in rows.game_id.values
    points = (6 * rows[['rushing_tds', 'passing_tds', 'def_tds', 'special_teams_tds',
                        'fumble_recovery_tds']].sum(axis=1)
              + 2 * (rows.safeties + rows.offensive_two_point_conversions
                     + rows.defensive_two_point_conversions)
              + rows.extra_points + 3 * rows.field_goals)
    assert points.equals(rows.actual_points)
    counts = rows.groupby('team').game_id.nunique()
    assert len(counts) == 32
    assert set(counts.index) == set(TEAM_NAMES.values())
    for team, count in counts.items():
        short = season == 2022 and team in ('Buffalo Bills', 'Cincinnati Bengals')
        assert count == standard - int(short), team
    assert not rows.duplicated(['team', 'week']).any()
    assert not rows.duplicated(['game_id', 'team']).any()
    assert not rows.duplicated(['game_id', 'venue']).any()
    inputs = pd.read_csv(legacy)
    assert list(inputs) == (
        'game_id date week team venue total_points rush_td pass_td safeties two_pointConv '
        'extra_points field_goals defense_td').split()
    dates = pd.to_datetime(rows.date, format='%Y-%m-%d')
    assert dates.dt.strftime('%Y-%m-%d').equals(rows.date)
    assert dates.dt.strftime('%m-%d-%Y').equals(inputs.date)
    for field in ('safeties', 'extra_points', 'field_goals'):
        assert inputs[field].equals(rows[field])
    assert inputs.rush_td.equals(rows.rushing_tds)
    assert inputs.pass_td.equals(rows.passing_tds)
    assert inputs.defense_td.equals(rows.def_tds + rows.special_teams_tds + rows.fumble_recovery_tds)
    assert inputs.two_pointConv.equals(rows.offensive_two_point_conversions
                                       + rows.defensive_two_point_conversions)
    assert inputs.week.equals(rows.week)
    assert inputs[['game_id', 'team', 'venue']].equals(rows[['game_id', 'team', 'venue']])
    assert inputs.total_points.equals(rows.actual_points)
    games = model.prepare_data(legacy, regular_season_input=True)
    data, teams = model.stan_data(games)
    assert data['N'] == expected and data['T'] == len(teams) == 32
    for side in ('home', 'away'):
        assert games[f'{side}_estimated_points'].equals(games[f'{side}_total_points'])


def test_2023_scoring_regressions():
    rows = pd.read_csv(OUT/'canonical_2023.csv').set_index(['week', 'team'])
    assert rows.index.is_unique
    # Blocked field goal and blocked punt returns.
    for week, team in [(1, 'DAL'), (13, 'IND')]:
        assert rows.loc[(week, normalize_team(team)), 'special_teams_tds'] == 1
    # Includes the Jets' two penalty safeties and Detroit's fumble safety.
    for week, team in [(3, 'BAL'), (4, 'NYJ'), (5, 'NYJ'), (6, 'LV'), (11, 'DET'),
                       (12, 'DEN'), (13, 'LA'), (14, 'LA'), (16, 'SF')]:
        assert rows.loc[(week, normalize_team(team)), 'safeties'] == 1
    titans = rows.loc[(13, normalize_team('TEN'))]
    assert titans.defensive_two_point_conversions == 1
    assert titans.offensive_two_point_conversions == 0
    for week, team in [(15, 'CIN'), (17, 'IND')]:
        row = rows.loc[(week, normalize_team(team))]
        assert row.def_tds == row.special_teams_tds == row.fumble_recovery_tds == 0
