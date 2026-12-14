import pandas as pd

if __package__:
    from .teams import normalize_team
else:
    from teams import normalize_team

ref = pd.read_csv("NFL_dataRaw.csv")
ref["date"] = pd.to_datetime(
    ref["date"], format="%m-%d-%Y"
)

ref = ref[ref["date"] < "2024-01-13"].copy()

nfl = pd.read_csv("output/nflverse_scoring.csv")
nfl = nfl[nfl["season"] == 2023].copy()

nfl["team"] = nfl["team"].map(normalize_team)

assert nfl["team"].notna().all(), "Unknown team"
assert len(ref) == 544
assert len(nfl) == 544

# Construct candidate equivalent scoring categories.
nfl["total_points"] = nfl["actual_points"]
nfl["rush_td"] = nfl["rushing_tds"]
nfl["pass_td"] = nfl["passing_tds"]
nfl["safeties"] = nfl["def_safeties"]

nfl["two_pointConv"] = (
    nfl["passing_2pt_conversions"]
    + nfl["rushing_2pt_conversions"]
    + nfl["def_2pt_made"]
)

nfl["extra_points"] = nfl["pat_made"]
nfl["field_goals"] = nfl["fg_made"]

nfl["defense_td"] = (
    nfl["def_tds"]
    + nfl["special_teams_tds"]
    + nfl["fumble_recovery_tds"]
)

# Effective rushing TD input used by the Stan model.
ref["model_rush_td"] = (
    ref["rush_td"] + ref["defense_td"]
)

nfl["model_rush_td"] = (
    nfl["rush_td"] + nfl["defense_td"]
)

FIELDS = [
    "total_points",
    "rush_td",
    "pass_td",
    "safeties",
    "two_pointConv",
    "extra_points",
    "field_goals",
    "defense_td",
    "model_rush_td",
]

KEYS = ["week", "team"]

merged = ref[KEYS + FIELDS].merge(
    nfl[KEYS + FIELDS],
    on=KEYS,
    how="outer",
    suffixes=("_mack", "_nflverse"),
    validate="one_to_one",
    indicator=True,
)

assert len(merged) == 544
assert merged["_merge"].eq("both").all()

print("Reference records:", len(ref))
print("nflverse records:", len(nfl))
print("Matched records:", len(merged))

print("\nCategory comparison:")
print(f"{'Category':22s} {'Matches':>8s} {'Differences':>12s}")
print("-" * 44)

for field in FIELDS:
    a = merged[f"{field}_mack"]
    b = merged[f"{field}_nflverse"]

    equal = a.eq(b)
    matches = int(equal.sum())
    differences = len(merged) - matches

    print(f"{field:22s} {matches:8d} {differences:12d}")

    if differences:
        merged.loc[
            ~equal,
            KEYS + [
                f"{field}_mack",
                f"{field}_nflverse",
            ],
        ].to_csv(
            f"output/reference_diff_{field}.csv",
            index=False,
        )

merged.to_csv(
    "output/reference_comparison.csv",
    index=False,
)