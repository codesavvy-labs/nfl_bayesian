"""Run explicitly with pytest after generating both historical seasons."""
import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from historical_data import normalize_team
from research.teams import TEAM_NAMES
import model

OUT = Path('output/historical')


@pytest.mark.parametrize('season', [2023, 2024])
def test_generated_season(season):
    manifest = json.loads((OUT/'manifest.json').read_text())
    canonical = OUT/f'canonical_{season}.csv'
    legacy = OUT/f'model_{season}.csv'
    for path in (canonical, legacy):
        assert hashlib.sha256(path.read_bytes()).hexdigest() == manifest['sha256'][path.name]
    rows = pd.read_csv(canonical)
    assert rows.season.eq(season).all()
    assert len(rows) == 544 and rows.game_id.nunique() == 272
    counts = rows.groupby('team').game_id.nunique()
    assert len(counts) == 32
    assert set(counts.index) == set(TEAM_NAMES.values())
    assert counts.eq(17).all(), counts[counts != 17]
    assert not rows.duplicated(['team', 'week']).any()
    assert not rows.duplicated(['game_id', 'team']).any()
    assert not rows.duplicated(['game_id', 'venue']).any()
    inputs = pd.read_csv(legacy)
    assert inputs.week.equals(rows.week)
    assert inputs[['game_id', 'team', 'venue']].equals(rows[['game_id', 'team', 'venue']])
    assert inputs.total_points.equals(rows.actual_points)
    games = model.prepare_data(legacy, regular_season_input=True)
    data, teams = model.stan_data(games)
    assert data['N'] == 272 and len(teams) == 32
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
