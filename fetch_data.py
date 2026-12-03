
import numpy as np
import pandas as pd

csv_url = (
    "https://wcc.sc.egov.usda.gov/reportGenerator/view_csv/customMultipleStationReport/daily/start_of_period/state=%2522CO%2522%2520AND%2520network=%2522SNTLT%2522,%2522SNTL%2522%2520AND%2520element=%2522SNWD%2522%2520AND%2520outServiceDate=%25222100-01-01%2522%257Cname/0,0/name,stationId,WTEQ::value,WTEQ::delta,SNWD::value,SNWD::delta?fitToScreen=false"
)

df = pd.read_csv(csv_url, comment="#")

name_col = df.columns[0]
swe_col  = df.columns[2]   # WTEQ::value (inches)
snwd_col = df.columns[4]   # SNWD::value (inches)

for c in df.columns[2:6]:
    df[c] = pd.to_numeric(df[c], errors="coerce")

# Require enough snow that the ratio isn't dominated by sensor noise
MIN_SWE  = 0.5   # inches; raise to 1.0 for cleaner results early season
MIN_SNWD = 2.0   # inches

ok = (df[swe_col] >= MIN_SWE) & (df[snwd_col] >= MIN_SNWD)

df["SLR"] = np.where(ok, df[snwd_col] / df[swe_col], np.nan)
df["density_pct"] = np.where(ok, 100 * df[swe_col] / df[snwd_col], np.nan)  # SWE/depth

df["SLR_note"] = np.select(
    [
        df[[swe_col, snwd_col]].isna().any(axis=1),
        (df[swe_col] < MIN_SWE) | (df[snwd_col] < MIN_SNWD),
    ],
    ["missing data", "too little snow"],
    default="ok",
)

out = df[[name_col, df.columns[1], swe_col, snwd_col, "SLR", "density_pct", "SLR_note"]]
print(out.sort_values("SLR", ascending=False).to_string(index=False))
print("\nStations with a value:", df["SLR"].notna().sum(), "of", len(df))
print("Median SLR:", df["SLR"].median())

df.to_csv("colorado_snotel_slr_pack.csv", index=False)
