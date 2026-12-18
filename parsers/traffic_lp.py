import argparse
import csv
import sys
from datetime import datetime


def escape_tag(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace(",", "\\,")
        .replace(" ", "\\ ")
        .replace("=", "\\=")
    )


def parse_timestamp_ns(ts_str: str) -> int:
    # Handles both "+00:00" and "Z" or "+HHMM"
    normalized = ts_str.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    dt = datetime.fromisoformat(normalized)
    return int(dt.timestamp() * 1_000_000_000)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert vehicle 1-min CSV to InfluxDB line protocol."
    )
    parser.add_argument("installation", help="Installation name for the tag")
    parser.add_argument(
        "csv_path",
        nargs="?",
        help="Input CSV path (omit to read from stdin)",
    )
    args = parser.parse_args()

    src = open(args.csv_path, encoding="utf-8", newline="") if args.csv_path else sys.stdin
    try:
        reader = csv.DictReader(src)
        inst_tag = escape_tag(args.installation)

        for row in reader:
            ts_ns = parse_timestamp_ns(row["timestamp"])
            fields = [
                f"car={int(row['car'])}i",
                f"small_LDV={int(row['small_LDV'])}i",
                f"large_LDV={int(row['large_LDV'])}i",
                f"HDV={int(row['HDV'])}i",
                f"bicycle={int(row['bicycle'])}i",
                f"total={int(row['total'])}i",
            ]
            line = (
                f"traffic,installation={inst_tag},instrument=camera "
                f"{','.join(fields)} {ts_ns}"
            )
            print(line)
    finally:
        if args.csv_path:
            src.close()


if __name__ == "__main__":
    main()

