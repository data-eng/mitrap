import argparse
import csv
import math
import re
from datetime import datetime, timezone
from pathlib import Path

IGOR_EPOCH_OFFSET = 2082844800  # Seconds between 1904-01-01 and 1970-01-01 UTC


def normalize_igor_text(text: str) -> str:
    """Normalize CRLF and classic Mac CR (^M) line endings to LF."""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _extract_wave_block(text: str, wave_name: str, kind: str) -> str:
    pattern = re.compile(
        rf"^WAVES(?:/[^\s]+|\s+[^\r\n]*?)*?\s+{re.escape(wave_name)}(?=\s|$)[ \t]*\n"
        rf"BEGIN[ \t]*\n(.*?)\nEND[ \t]*(?=\n|$)",
        re.MULTILINE | re.DOTALL | re.IGNORECASE,
    )
    match = pattern.search(text)
    if not match:
        found = re.findall(r"^WAVES[^\n]*", text, re.MULTILINE | re.IGNORECASE)
        preview = "\n  ".join(found[:20]) if found else "(none found)"
        raise ValueError(
            f"{kind} wave '{wave_name}' not found in file.\n"
            f"WAVES headers found (up to 20):\n  {preview}"
        )
    return match.group(1)


def parse_igor_2d_wave(text: str, wave_name: str) -> list[list[float]]:
    """Extract a 2D numeric wave (BEGIN ... END) from an Igor text file."""
    block = _extract_wave_block(text, wave_name, "2D")
    rows: list[list[float]] = []
    for line in block.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        rows.append([float(tok) for tok in stripped.split()])

    if not rows:
        raise ValueError(f"2D wave '{wave_name}' is empty.")

    col_counts = {len(r) for r in rows}
    if len(col_counts) != 1:
        raise ValueError(
            f"2D wave '{wave_name}' has inconsistent row lengths: {col_counts}"
        )
    return rows


def parse_igor_1d_wave(text: str, wave_name: str) -> list[float]:
    """Extract a 1D numeric wave (BEGIN ... END) from an Igor text file."""
    block = _extract_wave_block(text, wave_name, "1D")
    values: list[float] = []
    for line in block.splitlines():
        stripped = line.strip()
        if stripped:
            values.extend(float(tok) for tok in stripped.split())
    return values


def igor_ts_to_utc_iso(igor_seconds: list[float]) -> list[str]:
    """Convert Igor date/T seconds (1904 epoch) to UTC ISO-8601 strings."""
    return [
        datetime.fromtimestamp(t - IGOR_EPOCH_OFFSET, tz=timezone.utc).isoformat()
        for t in igor_seconds
    ]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert Igor Org_Specs + acsm_utc_time (.itx) to CSV."
    )
    parser.add_argument("input_itx", type=Path, help="Path to Igor .itx file")
    parser.add_argument("output_csv", type=Path, help="Path for output .csv")
    parser.add_argument("--wave", default="Org_Specs", help="2D organic wave name")
    parser.add_argument(
        "--err-wave",
        default="Orgspecs_err",
        help="Optional 2D error wave name (used with --include-err)",
    )
    parser.add_argument(
        "--time-wave",
        default="acsm_utc_time",
        help="1D timestamp wave name in Igor epoch seconds",
    )
    parser.add_argument(
        "--include-err",
        action="store_true",
        help="Compute propagated org_conc_err = sqrt(sum(err^2))",
    )
    parser.add_argument(
        "--include-specs",
        action="store_true",
        help="Also output individual species columns (org_00 .. org_N)",
    )
    parser.add_argument(
        "--clamp-nonneg",
        action="store_true",
        help="Clamp negative entries to 0.0 before summing",
    )
    args = parser.parse_args()

    raw_text = args.input_itx.read_text(encoding="utf-8", errors="replace")
    text = normalize_igor_text(raw_text)

    matrix = parse_igor_2d_wave(text, args.wave)
    timestamps = igor_ts_to_utc_iso(parse_igor_1d_wave(text, args.time_wave))

    n_rows = len(matrix)
    n_cols = len(matrix[0])
    if len(timestamps) != n_rows:
        raise ValueError(
            f"Timestamp count ({len(timestamps)}) does not match {args.wave} rows ({n_rows})."
        )

    err_matrix: list[list[float]] | None = None
    if args.include_err:
        err_matrix = parse_igor_2d_wave(text, args.err_wave)
        if len(err_matrix) != n_rows or len(err_matrix[0]) != n_cols:
            raise ValueError(
                f"{args.err_wave} shape ({len(err_matrix)}, {len(err_matrix[0])}) "
                f"does not match {args.wave} shape ({n_rows}, {n_cols})."
            )

    header = ["datetime", "org_conc"]
    if args.include_err:
        header.append("org_conc_err")
    if args.include_specs:
        header.extend(f"org_{j:02d}" for j in range(n_cols))

    args.output_csv.parent.mkdir(parents=True, exist_ok=True)
    with args.output_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(header)

        for i, (dt, row) in enumerate(zip(timestamps, matrix)):
            vals = [max(0.0, v) if args.clamp_nonneg else v for v in row]
            total_org = sum(vals)

            out_row = [dt, f"{total_org:.6g}"]
            if err_matrix is not None:
                total_err = math.sqrt(sum(e * e for e in err_matrix[i]))
                out_row.append(f"{total_err:.6g}")
            if args.include_specs:
                out_row.extend(f"{v:.6g}" for v in vals)
            writer.writerow(out_row)


if __name__ == "__main__":
    main()
