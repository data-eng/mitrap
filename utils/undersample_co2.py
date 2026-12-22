import sys
import pandas as pd
import re

INPUT_CSV = sys.argv[1]
OUTPUT_CSV = sys.argv[2]

# Read raw strings for co2 so we can preserve the input's decimal precision
df = pd.read_csv(INPUT_CSV, dtype={"co2": "string"})

if df.empty:
    empty_cols = [
        "datetime",
        "station_name",
        "instrument_name",
        "num_data_col",
        "num_meta_col",
        "co2",
        "sample_count",
    ]
    pd.DataFrame(columns=empty_cols).to_csv(OUTPUT_CSV, index=False)
    raise SystemExit(0)

# Infer max decimal places from the input co2 column
decimals = (
    df["co2"]
    .dropna()
    .str.strip()
    .map(lambda s: len(m.group(1)) if (m := re.search(r"\.(\d+)$", s)) else 0)
)
co2_decimals = int(decimals.max()) if not decimals.empty else 0

df["co2_num"] = pd.to_numeric(df["co2"], errors="coerce")

# Parse timezone-aware timestamps and preserve the original offset/tz for output
ts = pd.to_datetime(df["datetime"], format="%Y-%m-%d %H:%M:%S%z")
tz = ts.dt.tz
df["datetime"] = ts.dt.tz_convert("UTC")

# Capture constant metadata columns and increment num_meta_col for sample_count
meta_cols = ["station_name", "instrument_name", "num_data_col", "num_meta_col"]
meta = df.iloc[0][meta_cols].to_dict()
meta["num_meta_col"] = int(meta["num_meta_col"]) + 1

# Aggregate to 1-minute bins (right-aligned: (00:00:00, 00:01:00] -> 00:01:00)
df = df.sort_values("datetime").set_index("datetime")
agg = (
    df["co2_num"]
    .resample("1min", label="right", closed="right")
    .agg(co2="mean", sample_count="count")
    .dropna(subset=["co2"])
    .reset_index()
)

# Match input decimal places (keeps trailing zeros like 392.0)
agg["co2"] = agg["co2"].map(lambda v: f"{v:.{co2_decimals}f}")

# Restore timezone and metadata columns
agg["datetime"] = agg["datetime"].dt.tz_convert(tz).dt.strftime("%Y-%m-%d %H:%M:%S%z")
agg["datetime"] = agg["datetime"].str.replace(r"([+-]\d{2})(\d{2})$", r"\1:\2", regex=True)

for col, val in meta.items():
    agg[col] = val

# Keep exact input column order, appending sample_count only when present
input_cols = list(df.reset_index().columns)
base_cols = [c for c in input_cols if c in agg.columns]
extra_cols = ["sample_count"] if "sample_count" in agg.columns and "sample_count" not in base_cols else []
cols = [*base_cols, *extra_cols]

agg[cols].to_csv(OUTPUT_CSV, index=False)

