import nflreadpy as nfl
import polars as pl

schedules = nfl.load_schedules([2023, 2024])
stats = nfl.load_team_stats(
    [2023, 2024], summary_level="week"
)

schedules = schedules.filter(
    pl.col("game_type") == "REG"
)

home = schedules.select(
    "game_id",
    pl.col("home_team").alias("team"),
    pl.col("home_score").alias("actual_points"),
)

away = schedules.select(
    "game_id",
    pl.col("away_team").alias("team"),
    pl.col("away_score").alias("actual_points"),
)

scores = pl.concat([home, away])

data = scores.join(
    stats,
    on=["game_id", "team"],
    how="left",
    validate="1:1",
)

data = data.with_columns(
    (
        6 * (
            pl.col("rushing_tds")
            + pl.col("passing_tds")
            + pl.col("def_tds")
            + pl.col("special_teams_tds")
            + pl.col("fumble_recovery_tds")
            )
        + 2 * pl.col("def_safeties")
        + 2 * (
            pl.col("passing_2pt_conversions")
            + pl.col("rushing_2pt_conversions")
            + pl.col("def_2pt_made")
        )
        + pl.col("pat_made")
        + 3 * pl.col("fg_made")
    ).alias("estimated_points")
)

data = data.with_columns(
    (
        pl.col("actual_points")
        - pl.col("estimated_points")
    ).alias("difference")
)

mismatches = data.filter(
    (pl.col("difference") != 0)
    | pl.col("difference").is_null()
)

print("Regular-season games:", schedules.height)
print("Team-game records:", data.height)
print("Mismatches:", mismatches.height)
print("Exact matches:", data.height - mismatches.height)

print("\nDifference distribution:")
print(
    data.group_by("difference")
    .len()
    .sort("difference")
)

mismatches.write_csv(
    "output/scoring_mismatches.csv"
)

data.write_csv(
    "output/nflverse_scoring.csv"
)
print("\nTouchdown discrepancy investigation:")

print(
    data.group_by([
        "difference",
        "fumble_recovery_tds",
    ])
    .len()
    .sort([
        "difference",
        "fumble_recovery_tds",
    ])
)

print("\nMissing touchdown details:")

print(
    mismatches.select(
        "game_id",
        "team",
        "actual_points",
        "estimated_points",
        "rushing_tds",
        "passing_tds",
        "def_tds",
        "special_teams_tds",
        "fumble_recovery_tds",
    )
)