"""Audit whether public EPA data can support an enforcement outcome model."""

from collections import defaultdict
import csv
from datetime import date, datetime
from hashlib import file_digest, sha256
from io import BytesIO, TextIOWrapper
import json
from urllib.request import urlopen
from zipfile import ZipFile

from pyxlsb import open_workbook

from backend.services.utility_peers import SNAPSHOT_PATH, UtilitySnapshot
from .build_utility_pilot import OWNERSHIP_FILE, RAW_DIRECTORY, write_atomically

FEATURE_YEAR = 2023
FEATURE_RELEASE = date(2024, 10, 31)  # Conservative cutoff for EPA's October release
OUTCOME_START = date(2025, 1, 1)
OUTCOME_END = date(2026, 1, 1)
ECHO_URL = "https://echo.epa.gov/files/echodownloads/case_downloads.zip"
ECHO_PATH = RAW_DIRECTORY / "case_downloads.zip"
AUDIT_PATH = SNAPSHOT_PATH.with_name("enforcement_cohort_audit.json")


def facility_registry_ids(workbook, eligible_ids: set[int]) -> dict[int, str]:
    """Join the dashboard facilities to ECHO using EPA Facility Registry IDs."""
    matches = defaultdict(set)
    with workbook.get_sheet(str(FEATURE_YEAR)) as sheet:
        rows = sheet.rows()
        header = [cell.v for cell in next(rows)]
        facility_index = header.index("GHGRP FACILITY ID")
        registry_index = header.index("FRS ID (FACILITY)")
        for row in rows:
            facility_id = row[facility_index].v
            if facility_id not in eligible_ids:
                continue
            registry = str(row[registry_index].v or "").strip().removesuffix(".0")
            if registry.isdigit() and len(registry) == 12:
                matches[int(facility_id)].add(registry)
    return {facility: next(iter(registries)) for facility, registries in matches.items() if len(registries) == 1}


def csv_rows(archive, name):
    matches = [member for member in archive.namelist() if member.rsplit("/", 1)[-1].upper() == name]
    if len(matches) != 1:
        raise ValueError(f"Expected one {name} in the EPA archive, found {len(matches)}.")
    with TextIOWrapper(archive.open(matches[0]), encoding="utf-8-sig", errors="replace", newline="") as stream:
        yield from csv.DictReader(stream)


def settlements_by_registry(archive, eligible_registries):
    facilities_by_case = defaultdict(set)
    for row in csv_rows(archive, "CASE_FACILITIES.CSV"):
        registry = row["REGISTRY_ID"].strip()
        case = row["ACTIVITY_ID"].strip()
        if registry in eligible_registries and case:
            facilities_by_case[case].add(registry)

    cases_by_registry = defaultdict(set)
    for row in csv_rows(archive, "CASE_ENFORCEMENT_CONCLUSIONS.CSV"):
        case = row["ACTIVITY_ID"].strip()
        entered = row["SETTLEMENT_ENTERED_DATE"].strip()
        if case not in facilities_by_case or not entered:
            continue
        entered_date = datetime.strptime(entered, "%m/%d/%Y").date()
        if OUTCOME_START <= entered_date < OUTCOME_END:
            for registry in facilities_by_case[case]:
                cases_by_registry[registry].add(case)
    return cases_by_registry


def audit(snapshot, registry_by_facility, cases_by_registry):
    facilities = snapshot.years[FEATURE_YEAR]
    comparisons = []
    for company in snapshot.companies:
        footprint = {record.facility_id for record in facilities.get(company.cik, [])}
        registries = {registry_by_facility[facility] for facility in footprint if facility in registry_by_facility}
        observed_cases = set().union(*(cases_by_registry.get(registry, set()) for registry in registries))
        complete = bool(footprint) and footprint.issubset(registry_by_facility)
        # An incomplete join cannot support an unobserved outcome.
        outcome = True if observed_cases else (False if complete else None)
        comparisons.append({
            "ticker": company.ticker,
            "covered_facilities": len(footprint),
            "facilities_with_unambiguous_registry_id": len(footprint.intersection(registry_by_facility)),
            "observed_settlement_cases": len(observed_cases),
            "observed_outcome": outcome,
        })
    positive = sum(row["observed_outcome"] is True for row in comparisons)
    blockers = ["Only one outcome year has verified feature availability. Independent chronological evaluation is unavailable."]
    if positive == 0:
        blockers.append("No linked positive company outcomes were observed in the evaluation window.")
    return {
        "target": "At least one entered federal EPA settlement linked to a facility in the frozen footprint",
        "feature_reporting_year": FEATURE_YEAR,
        "feature_release_cutoff": FEATURE_RELEASE.isoformat(),
        "outcome_start": OUTCOME_START.isoformat(),
        "outcome_end_exclusive": OUTCOME_END.isoformat(),
        "companies_with_reported_emissions": sum(row["covered_facilities"] > 0 for row in comparisons),
        "company_count": len(comparisons),
        "observed_positive_companies": positive,
        "no_linked_settlement_companies": sum(row["observed_outcome"] is False for row in comparisons),
        "unknown_outcome_companies": sum(row["observed_outcome"] is None for row in comparisons),
        "linked_distinct_settlement_cases": len(set().union(*cases_by_registry.values())),
        "training_status": "blocked",
        "blockers": blockers,
        "companies": comparisons,
    }


def main():
    snapshot_bytes = SNAPSHOT_PATH.read_bytes()
    snapshot = UtilitySnapshot.model_validate_json(snapshot_bytes)
    ids = {record.facility_id for records in snapshot.years[FEATURE_YEAR].values() for record in records}
    ownership_path = RAW_DIRECTORY / OWNERSHIP_FILE
    with ownership_path.open("rb") as source:
        ownership_digest = file_digest(source, "sha256").hexdigest()
    if ownership_digest != snapshot.source_sha256[OWNERSHIP_FILE]:
        raise ValueError("The ownership source differs from the one used to build the utilities snapshot.")
    with open_workbook(str(ownership_path)) as workbook:
        registry_ids = facility_registry_ids(workbook, ids)
    if not ECHO_PATH.is_file():
        with urlopen(ECHO_URL, timeout=90) as response:
            write_atomically(ECHO_PATH, response)
    with ZipFile(ECHO_PATH) as archive:
        cases = settlements_by_registry(archive, set(registry_ids.values()))
    report = audit(snapshot, registry_ids, cases)
    with ECHO_PATH.open("rb") as source:
        echo_digest = file_digest(source, "sha256").hexdigest()
    report["sources"] = {
        "utility_snapshot_sha256": sha256(snapshot_bytes).hexdigest(),
        "ownership_sha256": ownership_digest,
        "echo_archive_sha256": echo_digest,
        "echo_url": ECHO_URL,
    }
    write_atomically(AUDIT_PATH, BytesIO((json.dumps(report, indent=2) + "\n").encode("utf-8")))
    print(f"Registry IDs matched: {len(registry_ids)}/{len(ids)} facilities.")
    print(json.dumps({key: value for key, value in report.items() if key != "companies"}, indent=2))


if __name__ == "__main__":
    main()
