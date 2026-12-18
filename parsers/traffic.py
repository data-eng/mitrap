import json
import sys
import pandas as pd

OUTPUT_CSV = "traffic_1min.csv"

VEHICLE_TYPES = ["car", "small_LDV", "large_LDV", "HDV", "bicycle"]

records = []
for line in sys.stdin:
    line = line.strip()
    if not line:
        continue
    row = json.loads(line)
    vehicles = row.get("vehicles") or {}
    ts = pd.to_datetime(row["timestamp"], format="%Y-%m-%d %H:%M:%S.%f", utc=True)
    rec = {"timestamp": ts}
    for vtype in VEHICLE_TYPES:
        rec[vtype] = int(vehicles.get(vtype, 0))
    records.append(rec)

if not records:
    cols = ["timestamp", *VEHICLE_TYPES, "total"]
    pd.DataFrame(columns=cols).to_csv(OUTPUT_CSV, index=False)
    raise SystemExit(0)

df = pd.DataFrame(records).sort_values("timestamp").set_index("timestamp")

# Right-aligned 1-minute bins in UTC: (00:00:00, 00:01:00] -> 00:01:00
agg = (
    df[VEHICLE_TYPES]
    .resample("1min", label="right", closed="right")
    .sum()
)

# Drop completely empty minutes if you only want active bins (remove to keep zeros)
agg = agg[agg.sum(axis=1) > 0]
agg["total"] = agg[VEHICLE_TYPES].sum(axis=1).astype(int)
agg[VEHICLE_TYPES] = agg[VEHICLE_TYPES].astype(int)

agg = agg.reset_index()
agg["timestamp"] = agg["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S+00:00")

cols = ["timestamp", *VEHICLE_TYPES, "total"]
agg[cols].to_csv(OUTPUT_CSV, index=False)


