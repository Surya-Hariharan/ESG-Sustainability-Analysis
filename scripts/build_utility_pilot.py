"""Build the local utilities peer snapshot from the EPA's 2023 release."""

import argparse
import hashlib
from io import BytesIO
from pathlib import Path
from shutil import copyfileobj
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen
from zipfile import ZipFile

from openpyxl import load_workbook
from pyxlsb import open_workbook

from backend.services.utility_peers import (
    EPA_DATA_URL,
    SEC_TICKERS_URL,
    SNAPSHOT_PATH,
    FacilityEmissions,
    UtilityCompany,
    UtilitySnapshot,
)


YEARS = (2021, 2022, 2023)
EPA_RELEASE = "https://www.epa.gov/system/files/other-files/2024-10"
EMISSIONS_FILE = "2023_data_summary_spreadsheets.zip"
OWNERSHIP_FILE = "ghgp_data_parent_company.xlsb"
RAW_DIRECTORY = SNAPSHOT_PATH.parents[1] / "raw" / "utilities-pilot"

# CIKs come from the SEC issuer list. Aliases are exact matches to EPA's parent names.
# This is a hand-selected group of electric utility companies with EPA coverage.
COHORT = (
    ("AEE", 1002910, "Ameren", ("AMEREN CORP",)),
    ("AEP", 4904, "American Electric Power", ("AMERICAN ELECTRIC POWER CO INC",)),
    ("AVA", 104918, "Avista", ("AVISTA CORP",)),
    ("CMS", 811156, "CMS Energy", ("CMS ENERGY CORP",)),
    ("CNP", 1130310, "CenterPoint Energy", ("CENTERPOINT ENERGY INC",)),
    ("D", 715957, "Dominion Energy", ("DOMINION ENERGY INC",)),
    ("DTE", 936340, "DTE Energy", ("DTE ENERGY CO",)),
    ("DUK", 1326160, "Duke Energy", ("DUKE ENERGY CORP",)),
    ("ED", 1047862, "Consolidated Edison", ("CONSOLIDATED EDISON INC",)),
    ("EIX", 827052, "Edison International", ("EDISON INTERNATIONAL",)),
    ("ETR", 65984, "Entergy", ("ENTERGY CORP",)),
    ("EVRG", 1711269, "Evergy", ("EVERGY INC",)),
    ("FE", 1031296, "FirstEnergy", ("FIRSTENERGY CORP",)),
    ("IDA", 1057877, "IDACORP", ("IDACORP INC",)),
    ("LNT", 352541, "Alliant Energy", ("ALLIANT ENERGY CORP",)),
    ("NEE", 753308, "NextEra Energy", ("NEXTERA ENERGY INC",)),
    ("NI", 1111711, "NiSource", ("NISOURCE INC",)),
    ("PEG", 788784, "Public Service Enterprise Group", ("PUBLIC SERVICE ENTERPRISE GROUP INC",)),
    ("PNW", 764622, "Pinnacle West Capital", ("PINNACLE WEST CAPITAL CORP",)),
    ("POR", 784977, "Portland General Electric", ("PORTLAND GENERAL ELECTRIC CO",)),
    ("PPL", 922224, "PPL", ("PPL CORP",)),
    ("SO", 92122, "Southern Company", ("THE SOUTHERN CO",)),
    ("SRE", 1032208, "Sempra", ("SEMPRA ENERGY", "SEMPRA ENERGY INC")),
    ("WEC", 783325, "WEC Energy Group", ("WEC ENERGY GROUP INC",)),
    ("XEL", 72903, "Xcel Energy", ("XCEL ENERGY INC",)),
)


def download_if_missing(path: Path) -> None:
    if path.is_file():
        return
    request = Request(f"{EPA_RELEASE}/{path.name}", headers={"User-Agent": "ESG Sustainability Analysis"})
    with urlopen(request, timeout=90) as response:
        write_atomically(path, response)


def write_atomically(path: Path, source) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as temporary:
        staging = Path(temporary.name)
        try:
            copyfileobj(source, temporary)
            temporary.close()
            staging.replace(path)
        finally:
            staging.unlink(missing_ok=True)


def columns(header, names):
    return [header.index(name) for name in names]


def read_emissions(archive: ZipFile, year: int) -> dict[int, tuple[str, float]]:
    with archive.open(f"ghgp_data_{year}.xlsx") as member:
        workbook = load_workbook(BytesIO(member.read()), read_only=True, data_only=True)
    try:
        rows = workbook["Direct Point Emitters"].iter_rows(min_row=4, max_col=14, values_only=True)
        id_index, name_index, emissions_index = columns(
            next(rows), ("Facility Id", "Facility Name", "Total reported direct emissions")
        )
        emissions = {}
        for row in rows:
            facility_id, name, value = row[id_index], row[name_index], row[emissions_index]
            if facility_id is None or value is None:
                continue
            facility_id = int(facility_id)
            if facility_id in emissions:
                raise ValueError(f"Duplicate EPA direct emitter {facility_id} in {year}")
            emissions[facility_id] = (str(name), float(value))
        return emissions
    finally:
        workbook.close()


def match_facilities(ownership, year, emissions, cik_by_alias):
    with ownership.get_sheet(str(year)) as sheet:
        rows = sheet.rows()
        id_index, year_index, holder_index, share_index = columns(
            [cell.v for cell in next(rows)],
            ("GHGRP FACILITY ID", "REPORTING YEAR", "PARENT COMPANY NAME", "PARENT CO. PERCENT OWNERSHIP"),
        )
        matched = {}
        for row in rows:
            alias = str(row[holder_index].v).strip().upper()
            cik = cik_by_alias.get(alias)
            if cik is None or row[id_index].v not in emissions:
                continue
            facility_id = int(row[id_index].v)
            if row[year_index].v != year:
                raise ValueError(f"Unexpected ownership year for facility {facility_id}")
            share = row[share_index].v
            if share is None or share == 0:
                continue
            name, direct_emissions = emissions[facility_id]
            record = FacilityEmissions(
                facility_id=facility_id, name=name, ownership_percent=share,
                direct_emissions_tco2e=direct_emissions,
            )
            company_rows = matched.setdefault(cik, {})
            if facility_id in company_rows and record != company_rows[facility_id]:
                raise ValueError(f"Conflicting ownership shares for CIK {cik}, facility {facility_id}, year {year}")
            company_rows[facility_id] = record
        combined_shares = {}
        for company_rows in matched.values():
            for row in company_rows.values():
                share = combined_shares.get(row.facility_id, 0) + row.ownership_percent
                if share > 100.01:
                    raise ValueError(f"Pilot shares exceed 100% for facility {row.facility_id} in {year}")
                combined_shares[row.facility_id] = share
        return {
            cik: sorted(facilities.values(), key=lambda row: row.facility_id)
            for cik, facilities in matched.items()
        }


def build_snapshot(raw_directory: Path) -> UtilitySnapshot:
    emissions_path = raw_directory / EMISSIONS_FILE
    ownership_path = raw_directory / OWNERSHIP_FILE
    companies = [UtilityCompany(ticker=ticker, cik=f"{cik:010d}", name=name) for ticker, cik, name, _ in COHORT]
    cik_by_alias = {alias: f"{cik:010d}" for _, cik, _, aliases in COHORT for alias in aliases}
    with ZipFile(emissions_path) as archive, open_workbook(str(ownership_path)) as ownership:
        years = {
            year: match_facilities(ownership, year, read_emissions(archive, year), cik_by_alias)
            for year in YEARS
        }
    if any(not facilities for facilities in years.values()):
        raise ValueError("At least one pilot year has no matched facilities.")
    return UtilitySnapshot(
        version=1,
        years=years,
        companies=companies,
        sources={
            "EPA dataset page": EPA_DATA_URL,
            "EPA direct emissions archive": f"{EPA_RELEASE}/{EMISSIONS_FILE}",
            "EPA parent ownership workbook": f"{EPA_RELEASE}/{OWNERSHIP_FILE}",
            "SEC company identifiers": SEC_TICKERS_URL,
        },
        source_sha256={
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (emissions_path, ownership_path)
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Use EPA files already in the local data folder")
    args = parser.parse_args()
    if not args.offline:
        for filename in (EMISSIONS_FILE, OWNERSHIP_FILE):
            download_if_missing(RAW_DIRECTORY / filename)
    snapshot = build_snapshot(RAW_DIRECTORY)
    write_atomically(SNAPSHOT_PATH, BytesIO(snapshot.model_dump_json(indent=2).encode("utf-8")))
    print(f"Built {SNAPSHOT_PATH.name} for {len(snapshot.companies)} companies.")
    for year, facilities in snapshot.years.items():
        print(f"{year}: {len(facilities)} companies with observations and "
              f"{len({item.facility_id for rows in facilities.values() for item in rows})} distinct facilities.")


if __name__ == "__main__":
    main()
