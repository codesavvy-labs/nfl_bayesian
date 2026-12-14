import nflreadpy as nfl

SEASONS = [2023, 2024]

schedules = nfl.load_schedules(SEASONS)
team_stats = nfl.load_team_stats(
    SEASONS, summary_level="week"
)
pbp = nfl.load_pbp(SEASONS)

for name, df in [
    ("Schedules", schedules),
    ("Team statistics", team_stats),
    ("Play-by-play", pbp),
]:
    print(f"\n{'=' * 60}")
    print(name)
    print(f"Rows: {df.height}")
    print(f"Columns: {df.width}")

    for column, dtype in df.schema.items():
        print(f"  {column:40s} {dtype}")