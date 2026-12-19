import argparse
import json
import os
import pickle
import re
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

TS_RE = re.compile(
    r".*_(\d{2})-(\d{2})-(\d{4})_(\d{2})-(\d{2})-(\d{2})(?:\.[^.]+)?$"
)


def parse_filename_utc(name: str) -> str:
    m = TS_RE.match(name)
    if not m:
        raise ValueError(f"Could not extract UTC timestamp from filename: {name}")
    month, day, year, hour, minute, second = map(int, m.groups())
    dt = datetime(year, month, day, hour, minute, second, tzinfo=timezone.utc)
    return dt.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def convert_to_lines(pkl_path_str: str) -> list[str]:
    pkl_path = Path(pkl_path_str)
    base_ts = parse_filename_utc(pkl_path.name)

    with open(pkl_path, "rb") as f:
        data = pickle.load(f)

    if hasattr(data, "to_dict") and hasattr(data, "columns"):
        records = data.to_dict(orient="records")
    elif isinstance(data, dict):
        records = [
            {"timestamp": k, "vehicles": v}
            if not isinstance(v, dict) or "vehicles" not in v
            else v
            for k, v in data.items()
        ]
    else:
        records = data

    dumps = json.dumps
    lines: list[str] = []
    append = lines.append

    for item in records:
        if isinstance(item, dict) and "vehicles" in item:
            ts = item.get("timestamp") or item.get("ts") or base_ts
            vehicles = item["vehicles"]
        elif isinstance(item, dict):
            ts = item.get("timestamp") or item.get("ts") or base_ts
            vehicles = {k: v for k, v in item.items() if k not in {"timestamp", "ts"}}
        else:
            ts = base_ts
            vehicles = item
        append(dumps({"timestamp": str(ts), "vehicles": vehicles}, separators=(",", ":")))

    return lines


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Merge many traffic .pkl files into one .jsonl file."
    )
    parser.add_argument("input_dir", help="Directory containing .pkl files")
    parser.add_argument("output_jsonl", help="Output merged JSONL path")
    parser.add_argument("--workers", type=int, default=os.cpu_count() or 4)
    parser.add_argument("--chunksize", type=int, default=256)
    args = parser.parse_args()

    files = sorted(str(p) for p in Path(args.input_dir).rglob("*.pkl"))
    total = len(files)
    done = 0
    errors = 0
    written_lines = 0

    out_path = Path(args.output_jsonl)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with open(out_path, "w", encoding="utf-8", newline="\n") as out:
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            # executor.map preserves input order (unlike as_completed)
            futures = ((p, pool.submit(convert_to_lines, p)) for p in files)
            # Materialize list only if RAM allows; for 120k paths it's ~10-20 MB
            pending = list(futures)
            for pkl_str, fut in pending:
                done += 1
                try:
                    lines = fut.result()
                    if lines:
                        out.write("\n".join(lines) + "\n")
                        written_lines += len(lines)
                except Exception as exc:
                    errors += 1
                    if errors <= 20:
                        print(f"ERR {pkl_str}: {exc}")
                if done % 10000 == 0 or done == total:
                    print(
                        f"Progress: {done}/{total} files, {written_lines} lines (errors={errors})"
                    )


if __name__ == "__main__":
    main()

