import pandas as pd
import nflreadpy as nfl

comparison = pd.read_csv(
    "output/reference_comparison.csv"
)

fields = [
    "safeties",
    "two_pointConv",
    "defense_td",
]

mask = pd.Series(False, index=comparison.index)

for field in fields:
    mask |= (
        comparison[f"{field}_mack"]
        != comparison[f"{field}_nflverse"]
    )

affected = comparison.loc[mask].copy()

# Load independent play-by-play and schedule data.
pbp = nfl.load_pbp([2023]).to_pandas()
schedules = nfl.load_schedules([2023]).to_pandas()

schedules = schedules[
    schedules["game_type"] == "REG"
]

# Translate team abbreviations using nflverse.
teams = nfl.load_teams().to_pandas()

team_lookup = dict(
    zip(teams["team_name"], teams["team_abbr"])
)

report = []

for _, row in affected.iterrows():
    week = row["week"]
    team = row["team"]
    abbr = team_lookup.get(team)
    # Normalize team abbreviations to schedule conventions.
    if abbr == "LAR":
        abbr = "LA"
    if abbr is None:
        raise ValueError(f"Unknown team: {team}")

    games = schedules[
        (schedules["week"] == week)
        & (
            (schedules["home_team"] == abbr)
            | (schedules["away_team"] == abbr)
        )
    ]

    assert len(games) == 1, (week, team)

    game_id = games.iloc[0]["game_id"]

    plays = pbp[pbp["game_id"] == game_id]

    # Include scoring plays for both teams so that
    # incorrect scoring-team attribution is visible.
    scoring = plays[
        (plays["touchdown"] == 1)
        | (plays["safety"] == 1)
        | (
            plays["two_point_conv_result"]
            == "success"
        )
        | (plays["defensive_two_point_conv"] == 1)
    ]

    print("\n" + "=" * 80)
    print(f"Week {week}: {team}")
    print(f"Game: {game_id}")

    for field in fields:
        a = row[f"{field}_mack"]
        b = row[f"{field}_nflverse"]

        if a != b:
            print(f"{field}: Mack={a}, nflverse={b}")

    print("\nScoring plays:")

    for _, play in scoring.iterrows():
        print(f"  Q{play['qtr']} | {play['desc']}")

        report.append({
            "affected_team": team,
            "week": week,
            "game_id": game_id,
            "play_id": play["play_id"],
            "quarter": play["qtr"],
            "description": play["desc"],
        })

pd.DataFrame(report).to_csv(
    "output/scoring_event_verification.csv",
    index=False,
)

print("\nAffected team-game records:", len(affected))