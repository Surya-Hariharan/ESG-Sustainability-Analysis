"""Local GHGRP snapshots and comparisons for the electric utility pilot."""

from pathlib import Path
from statistics import median
from typing import Literal

from pydantic import BaseModel, Field


SNAPSHOT_PATH = Path(__file__).resolve().parents[2] / "data" / "processed" / "utility_peers.json"
EPA_DATA_URL = "https://www.epa.gov/ghgreporting/data-sets"
SEC_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"


class UtilityCompany(BaseModel):
    ticker: str
    name: str
    cik: str = Field(pattern=r"^\d{10}$")


class FacilityEmissions(BaseModel):
    facility_id: int
    name: str
    ownership_percent: float = Field(gt=0, le=100)
    direct_emissions_tco2e: float = Field(ge=0, allow_inf_nan=False)


class UtilitySnapshot(BaseModel):
    version: Literal[1]
    years: dict[int, dict[str, list[FacilityEmissions]]]
    companies: list[UtilityCompany]
    sources: dict[str, str]
    source_sha256: dict[str, str]


class UtilityComparison(UtilityCompany):
    sec_filings_url: str
    facilities: list[FacilityEmissions]
    attributed_emissions_tco2e: float | None
    peer_count: int
    peer_median_tco2e: float | None


class UtilityPeerResponse(BaseModel):
    year: int
    years: list[int]
    sources: dict[str, str]
    companies: list[UtilityComparison]


def compare_utilities(snapshot: UtilitySnapshot, year: int | None) -> UtilityPeerResponse:
    years = sorted(snapshot.years, reverse=True)
    selected_year = years[0] if year is None else year
    facilities_by_cik = snapshot.years[selected_year]
    totals = {
        cik: round(sum(row.direct_emissions_tco2e * row.ownership_percent / 100 for row in facilities), 3)
        for cik, facilities in facilities_by_cik.items()
        if facilities
    }
    companies = []
    for company in snapshot.companies:
        other_totals = [total for cik, total in totals.items() if cik != company.cik]
        companies.append(UtilityComparison(
            **company.model_dump(),
            sec_filings_url=f"https://www.sec.gov/edgar/browse/?CIK={int(company.cik)}",
            facilities=facilities_by_cik.get(company.cik, []),
            attributed_emissions_tco2e=totals.get(company.cik),
            peer_count=len(other_totals),
            peer_median_tco2e=median(other_totals) if other_totals else None,
        ))
    return UtilityPeerResponse(year=selected_year, years=years, sources=snapshot.sources, companies=companies)
