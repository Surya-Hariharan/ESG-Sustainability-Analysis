"""Validate the raw ESG ratings CSV and optionally load it into PostgreSQL.

Usage (from the repository root):
  python -m scripts.import_ratings                      # validate only, write report
  python -m scripts.import_ratings --load               # validate, then load accepted rows

Rows with a hard error are rejected and listed in the report. Missing values stay
missing (NULL); nothing is imputed. Warnings flag rows that load but disagree with
the documented rating rule.
"""

import argparse
import csv
import json
import re
import sys
from pathlib import Path

from backend.services.rating_rule import estimate_rating

SOURCE_COLUMNS = {
    "Symbol": "symbol", "Name": "name", "Address": "address", "Sector": "sector",
    "Industry": "industry", "Full Time Employees": "full_time_employees",
    "Description": "description", "Total ESG Risk score": "total_esg_risk_score",
    "Environment Risk Score": "environment_risk_score", "Governance Risk Score": "governance_risk_score",
    "Social Risk Score": "social_risk_score", "Controversy Level": "controversy_level",
    "Controversy Score": "controversy_score", "ESG Risk Percentile": "esg_risk_percentile",
    "ESG Risk Level": "esg_risk_level",
}
SCORES = ("total_esg_risk_score", "environment_risk_score", "social_risk_score", "governance_risk_score")
TIER_OF_LEVEL = {"Negligible": "Low", "Low": "Low", "Medium": "Medium", "High": "High", "Severe": "High"}
MISSING = {"", "n/a", "na", "none", "null", "nan"}


def _blank(value):
    return value is None or value.strip().lower() in MISSING


def _number(value, name, low, high, errors):
    if _blank(value):
        return None
    try:
        number = float(value.replace(",", ""))
    except ValueError:
        errors.append(f"{name} is not a number: {value!r}")
        return None
    if not low <= number <= high:
        errors.append(f"{name} {number:g} is outside {low:g}-{high:g}")
        return None
    return number


def validate_row(raw: dict) -> tuple[dict | None, list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    row = {target: (raw.get(source) or "").strip() or None for source, target in SOURCE_COLUMNS.items()}
    if not row["symbol"]:
        errors.append("symbol is missing")
    if not row["name"]:
        errors.append("name is missing")
    for column in SCORES:
        row[column] = _number(row[column], column, 0, 100, errors)
    row["controversy_score"] = _number(row["controversy_score"], "controversy_score", 0, 5, errors)
    employees = _number(row["full_time_employees"], "full_time_employees", 0, 2_147_483_647, errors)
    row["full_time_employees"] = None if employees is None else int(employees)
    percentile = row["esg_risk_percentile"]
    if percentile is not None:
        match = re.match(r"\s*(\d+)", percentile)
        row["esg_risk_percentile"] = float(match.group(1)) if match and float(match.group(1)) <= 100 else None
        if row["esg_risk_percentile"] is None:
            errors.append(f"esg_risk_percentile is unreadable: {percentile!r}")
    if errors:
        return None, errors, warnings

    parts = [row[c] for c in SCORES[1:]]
    total = row["total_esg_risk_score"]
    if total is not None and None not in parts:
        if abs(total - sum(parts)) > 0.15:
            warnings.append(f"total {total:g} differs from E+S+G {sum(parts):.1f}")
        expected = TIER_OF_LEVEL.get(row["esg_risk_level"] or "")
        estimate = estimate_rating(*parts)
        if expected and expected != estimate.risk_level and not estimate.near_boundary:
            warnings.append(f"level {row['esg_risk_level']} disagrees with rule tier {estimate.risk_level}")
    elif total is None and any(row[c] is not None for c in SCORES[1:]):
        warnings.append("component scores present but total is missing")
    return row, errors, warnings


def validate(path: Path) -> tuple[list[dict], dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [column for column in SOURCE_COLUMNS if column not in (reader.fieldnames or [])]
        if missing:
            raise SystemExit(f"CSV is missing required columns: {', '.join(missing)}")
        source_rows = list(reader)

    accepted, rejected, warned, seen = [], [], [], set()
    for number, raw in enumerate(source_rows, start=2):
        row, errors, warnings = validate_row(raw)
        if row and row["symbol"].upper() in seen:
            row, errors = None, [f"duplicate symbol {raw['Symbol']!r}"]
        if row is None:
            rejected.append({"line": number, "symbol": raw.get("Symbol"), "errors": errors})
            continue
        seen.add(row["symbol"].upper())
        accepted.append(row)
        if warnings:
            warned.append({"line": number, "symbol": row["symbol"], "warnings": warnings})

    def count_missing(column):
        return sum(row[column] is None for row in accepted)

    report = {
        "source": str(path),
        "rows_read": len(source_rows),
        "accepted": len(accepted),
        "rejected": len(rejected),
        "missing_values": {
            column: count_missing(column)
            for column in (*SCORES, "controversy_score", "full_time_employees", "sector")
        },
        "rejected_rows": rejected,
        "warning_rows": warned,
    }
    return accepted, report


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--csv", type=Path, default=Path("data/raw/dataset.csv"))
    parser.add_argument("--report", type=Path, default=Path("data/processed/import_report.json"))
    parser.add_argument("--table", default="esg_companies")
    parser.add_argument("--load", action="store_true", help="insert accepted rows into PostgreSQL")
    parser.add_argument("--allow-rejects", action="store_true", help="load even when rows were rejected")
    args = parser.parse_args(argv)

    accepted, report = validate(args.csv)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Read {report['rows_read']}, accepted {report['accepted']}, rejected {report['rejected']}, "
          f"warnings {len(report['warning_rows'])}. Report: {args.report}")

    if not args.load:
        return 0
    if report["rejected"] and not args.allow_rejects:
        print("Refusing to load: rows were rejected. Fix them or pass --allow-rejects.", file=sys.stderr)
        return 1
    import pandas as pd
    from dotenv import load_dotenv

    from backend.database_utils import load_dataframe_to_db

    load_dotenv(".env")
    frame = pd.DataFrame(accepted, columns=list(SOURCE_COLUMNS.values())).astype(object)
    frame = frame.where(frame.notna(), None)
    print(f"Inserted {load_dataframe_to_db(frame, args.table)} rows into {args.table}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
