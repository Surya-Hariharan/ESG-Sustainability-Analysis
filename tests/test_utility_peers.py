from backend.services.utility_peers import (
    FacilityEmissions,
    UtilityCompany,
    UtilitySnapshot,
    compare_utilities,
)


def test_peer_comparison_uses_ownership_and_excludes_missing_and_selected_companies():
    companies = [
        UtilityCompany(ticker=ticker, name=ticker, cik=f"{cik:010d}")
        for cik, ticker in enumerate(("ALFA", "BETA", "GAMMA", "DELTA"), start=1)
    ]
    snapshot = UtilitySnapshot(
        version=1,
        years={
            2022: {},
            2023: {
                companies[0].cik: [
                    FacilityEmissions(facility_id=1, name="Shared plant", ownership_percent=25, direct_emissions_tco2e=100),
                    FacilityEmissions(facility_id=2, name="Owned plant", ownership_percent=100, direct_emissions_tco2e=10),
                ],
                companies[1].cik: [
                    FacilityEmissions(facility_id=1, name="Shared plant", ownership_percent=75, direct_emissions_tco2e=100),
                ],
                companies[2].cik: [
                    FacilityEmissions(facility_id=3, name="Zero reporter", ownership_percent=100, direct_emissions_tco2e=0),
                ],
            },
        },
        companies=companies,
        sources={},
        source_sha256={},
    )

    comparison = compare_utilities(snapshot, None)
    alfa, _, gamma, delta = comparison.companies

    assert comparison.years == [2023, 2022]
    assert comparison.year == 2023
    assert alfa.attributed_emissions_tco2e == 35
    assert alfa.peer_count == 2
    assert alfa.peer_median_tco2e == 37.5
    assert gamma.attributed_emissions_tco2e == 0
    assert delta.attributed_emissions_tco2e is None
    assert delta.peer_median_tco2e == 35

    earlier = compare_utilities(snapshot, 2022)
    assert all(company.peer_count == 0 and company.peer_median_tco2e is None for company in earlier.companies)
