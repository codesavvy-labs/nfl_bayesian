"""Build validated regular-season CSVs from nflverse weekly team totals."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date, datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
from tempfile import TemporaryDirectory

from research.teams import TEAM_NAMES, normalize_team

SEASONS = (2023, 2024)
KEYS = ('season', 'week', 'game_id')
SCHEDULE = (*KEYS, 'gameday', 'home_team', 'away_team', 'home_score', 'away_score')
TDS = ('rushing_tds', 'passing_tds', 'def_tds', 'special_teams_tds', 'fumble_recovery_tds')
COUNTS = (*TDS, 'def_safeties', 'passing_2pt_conversions', 'rushing_2pt_conversions',
          'def_2pt_made', 'pat_made', 'fg_made')
STATS = (*KEYS, 'team', 'opponent_team', *COUNTS)


def acquire(seasons):
    import nflreadpy as nfl
    try:
        return (nfl.load_schedules(seasons),
                nfl.load_team_stats(seasons, summary_level='week'))
    except Exception as exc:
        raise RuntimeError(f'nflverse acquisition failed for {seasons}: {exc}') from exc


def regular_rows(frame, kind, columns, seasons):
    missing = set((*columns, kind)) - set(frame.columns)
    if missing:
        raise ValueError(f'{kind} source missing columns {sorted(missing)}')
    for row in frame.select(kind, *columns).iter_rows(named=True):
        if row['season'] not in seasons:
            raise ValueError(f"Unexpected season {row['season']} for {row['game_id']}")
        if row[kind] in ('POST', 'WC', 'DIV', 'CON', 'SB'):
            continue
        if row[kind] != 'REG':
            raise ValueError(f"Unexpected {kind} {row[kind]!r} for {row['game_id']}")
        for field in columns:
            if row[field] is None or not str(row[field]).strip():
                raise ValueError(f"Missing {field} in {kind} source for {row['game_id']}")
        if not isinstance(row['game_id'], str):
            raise ValueError(f"Invalid game_id {row['game_id']!r}")
        if type(row['week']) is not int or not 1 <= row['week'] <= 18:
            raise ValueError(f"Invalid week for {row['game_id']}")
        yield row


def count(row, field):
    value = row[field]
    if type(value) not in (int, float) or value < 0 or value % 1 != 0:
        raise ValueError(f"{row['game_id']}: expected nonnegative integer {field}, got {value!r}")
    return int(value)


def check_score(row, touchdowns, conversions, recorded):
    estimated = (6 * touchdowns + 2 * (row['safeties'] + conversions)
                 + row['extra_points'] + 3 * row['field_goals'])
    if estimated != recorded:
        raise ValueError(f"{row['game_id']} {row['team']}: reconstructed {estimated}, "
                         f"recorded {recorded}. Check for unsupported or overlapping scoring events")


def canonical_rows(schedule, stats, seasons):
    weekly = {}
    for stat in regular_rows(stats, 'season_type', STATS, seasons):
        key = stat['game_id'], normalize_team(stat['team'])
        if key in weekly:
            raise ValueError(f'Duplicate team statistics for {key}')
        weekly[key] = stat

    records = []
    games = set()
    for game in regular_rows(schedule, 'game_type', SCHEDULE, seasons):
        gid = game['game_id']
        if gid in games:
            raise ValueError(f'Duplicate scheduled game {gid}')
        games.add(gid)
        home, away = (normalize_team(game[f'{side}_team']) for side in ('home', 'away'))
        if home == away:
            raise ValueError(f'{gid}: expected two opposing teams')
        # nflverse game IDs encode the designated road and home teams, even at neutral sites.
        parts = gid.split('_')
        if (len(parts) != 4 or parts[:2] != [str(game['season']), f"{game['week']:02d}"]
                or [normalize_team(code) for code in parts[2:]] != [away, home]):
            raise ValueError(f'{gid}: game ID disagrees with season, week or venue assignments')
        day = date.fromisoformat(game['gameday'])
        if day.year != game['season'] + (day.month == 1):
            raise ValueError(f'{gid}: date {day} outside requested season')
        for team, opponent, venue, score in ((home, away, 'Home', 'home_score'),
                                             (away, home, 'Road', 'away_score')):
            stat = weekly.pop((gid, team), None)
            if stat is None:
                raise ValueError(f'Missing statistics for {gid} {team}')
            if (normalize_team(stat['opponent_team']) != opponent
                    or any(stat[k] != game[k] for k in KEYS)):
                raise ValueError(f'{gid} {team}: opponent, week or season disagrees with schedule')
            values = {k: count(stat, k) for k in COUNTS}
            row = {k: game[k] for k in KEYS}
            row.update(date=day.isoformat(), team=team, opponent=opponent, venue=venue,
                       actual_points=count(game, score))
            row.update({k: values[k] for k in TDS})
            row.update(safeties=values['def_safeties'],
                       offensive_two_point_conversions=values['passing_2pt_conversions']
                       + values['rushing_2pt_conversions'],
                       defensive_two_point_conversions=values['def_2pt_made'],
                       extra_points=values['pat_made'], field_goals=values['fg_made'])
            check_score(row, sum(row[k] for k in TDS),
                        row['offensive_two_point_conversions'] + row['defensive_two_point_conversions'],
                        row['actual_points'])
            records.append(row)
    if weekly:
        raise ValueError(f'Unmatched statistics for {next(iter(weekly))}')
    return sorted(records, key=lambda r: (r['season'], r['week'], r['game_id'], r['venue']))


def model_row(row):
    legacy = dict(game_id=row['game_id'], date=date.fromisoformat(row['date']).strftime('%m-%d-%Y'),
                  week=row['week'], team=row['team'], venue=row['venue'],
                  total_points=row['actual_points'], rush_td=row['rushing_tds'],
                  pass_td=row['passing_tds'], safeties=row['safeties'],
                  two_pointConv=row['offensive_two_point_conversions']
                  + row['defensive_two_point_conversions'],
                  extra_points=row['extra_points'], field_goals=row['field_goals'],
                  defense_td=row['def_tds'] + row['special_teams_tds'] + row['fumble_recovery_tds'])
    check_score(legacy, legacy['rush_td'] + legacy['pass_td'] + legacy['defense_td'],
                legacy['two_pointConv'], legacy['total_points'])
    return legacy


def validate_team_schedules(season, data):
    weeks = defaultdict(Counter)
    for row in data:
        weeks[row['team']][row['week']] += 1

    expected = set(TEAM_NAMES.values())
    failures = []
    if len(weeks) != 32:
        failures.append(f'expected 32 distinct teams, got {len(weeks)}')
    for team in sorted(expected - weeks.keys()):
        failures.append(f'{team} missing from schedule')
    for team in sorted(weeks.keys() - expected):
        failures.append(f'{team} unrecognized team')
    for team, appearances in weeks.items():
        games = sum(appearances.values())
        if games != 17:
            failures.append(f'{team} expected 17 games, got {games}')
        for week, count_in_week in appearances.items():
            if count_in_week > 1:
                failures.append(f'{team} scheduled {count_in_week} times in week {week}')
    if failures:
        raise ValueError(f"{season}: " + "; ".join(failures))


def generate(seasons, out):
    if not seasons or len(set(seasons)) != len(seasons) or set(seasons) - set(SEASONS):
        raise ValueError(f'Specify each requested season once from {SEASONS}')
    schedule, stats = acquire(seasons)
    manifest = dict(requested_seasons=seasons, source='nflverse schedules and weekly team stats',
                    acquired_utc=datetime.now(timezone.utc).isoformat(),
                    versions={'python': platform.python_version(),
                              **{k: version(k) for k in ('nflreadpy', 'polars')}},
                    seasons={}, sha256={})
    rows = canonical_rows(schedule, stats, seasons)
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out) as staging:
        stage = Path(staging)
        for season in seasons:
            data = [r for r in rows if r['season'] == season]
            games = len({r['game_id'] for r in data})
            if games != 272 or len(data) != 544:
                raise ValueError(f'{season}: expected 272 games / 544 team records, got {games} / {len(data)}')
            validate_team_schedules(season, data)
            for label, records in [('canonical', data), ('model', list(map(model_row, data)))]:
                path = stage / f'{label}_{season}.csv'
                with path.open('w', newline='', encoding='utf-8') as stream:
                    writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator='\n')
                    writer.writeheader()
                    writer.writerows(records)
                manifest['sha256'][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
            manifest['seasons'][season] = dict(games=games, team_records=len(data),
                                               schedule_matches=len(data), canonical_score_matches=len(data),
                                               model_score_matches=len(data), validation='passed')
        name = 'manifest.json'
        (stage / name).write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
        for filename in [*manifest['sha256'], name]:
            (stage / filename).replace(out / filename)
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seasons', required=True, nargs='+', type=int, choices=SEASONS)
    parser.add_argument('--out', type=Path, default=Path('output/historical'), help='CSV and manifest directory')
    args = parser.parse_args(argv)
    try:
        manifest = generate(args.seasons, args.out)
    except (ValueError, RuntimeError, OSError, ImportError) as exc:
        parser.error(str(exc))
    for season, result in manifest['seasons'].items():
        print(f"{season}: {result['games']} games, {result['team_records']} team records, "
              "schedule and both score checks passed")
    print(args.out / 'manifest.json')


if __name__ == '__main__':
    main()
