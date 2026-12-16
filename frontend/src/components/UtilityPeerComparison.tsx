import { useId, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { api, type ApiError, type UtilityPeerData } from '@/services/apiClient';

const number = new Intl.NumberFormat('en-US', { maximumFractionDigits: 3 });
const formatEmissions = (value: number | null) => value === null ? 'Unavailable' : number.format(value);
const selectClass = 'block w-full rounded-md border border-border bg-background px-3 py-2';

export default function UtilityPeerComparison() {
  const fieldId = useId();
  const [year, setYear] = useState<number>();
  const [ticker, setTicker] = useState('DUK');
  const { data, error, isPending } = useQuery<UtilityPeerData, ApiError>({
    queryKey: ['utility-peers', year],
    queryFn: ({ signal }) => api.getUtilityPeers(year, signal),
    placeholderData: (previous) => previous,
    retry: false,
  });
  const company = data?.companies.find((item) => item.ticker === ticker) ?? data?.companies[0];

  return (
    <Card className="mb-8">
      <CardHeader>
        <CardTitle>Reported emissions for U.S. utilities</CardTitle>
        <p className="text-sm text-muted-foreground">
          Compare ownership-weighted emissions from covered EPA facilities, in metric tons CO₂e.
        </p>
      </CardHeader>
      <CardContent>
        {isPending && <p role="status">Loading utility comparisons…</p>}
        {error && <p role="status">{error.message}</p>}
        {data && company && (
          <div className="space-y-5">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1">
                <label className="text-sm font-medium" htmlFor={`${fieldId}-company`}>Company</label>
                <select id={`${fieldId}-company`} className={selectClass} value={company.ticker} onChange={(event) => setTicker(event.target.value)}>
                  {data.companies.map(({ cik, ticker, name }) => <option key={cik} value={ticker}>{name} ({ticker})</option>)}
                </select>
              </div>
              <div className="space-y-1">
                <label className="text-sm font-medium" htmlFor={`${fieldId}-year`}>Reporting year</label>
                <select id={`${fieldId}-year`} className={selectClass} value={year ?? data.year} onChange={(event) => setYear(Number(event.target.value))}>
                  {data.years.map((option) => <option key={option} value={option}>{option}</option>)}
                </select>
              </div>
            </div>
            <dl className="grid gap-4 sm:grid-cols-3" aria-live="polite">
              <div><dt className="text-sm text-muted-foreground">{company.ticker} emissions in {data.year}</dt><dd className="text-xl font-semibold">{formatEmissions(company.attributed_emissions_tco2e)}</dd></div>
              <div><dt className="text-sm text-muted-foreground">Median of {company.peer_count} other reporting peers</dt><dd className="text-xl font-semibold">{formatEmissions(company.peer_median_tco2e)}</dd></div>
              <div><dt className="text-sm text-muted-foreground">Matched facilities</dt><dd className="text-xl font-semibold">{company.facilities.length}</dd></div>
            </dl>
            <div className="flex flex-wrap gap-x-4 gap-y-2 text-sm">
              <a href={company.sec_filings_url} className="underline" target="_blank" rel="noreferrer">SEC filings for {company.ticker}</a>
              {Object.entries(data.sources).filter(([label]) => label.startsWith('EPA')).map(([label, url]) => (
                <a key={label} href={url} className="underline" target="_blank" rel="noreferrer">{label}</a>
              ))}
            </div>
            {company.facilities.length > 0 && (
              <details>
                <summary className="cursor-pointer text-sm font-medium">View matching facility records</summary>
                <div className="overflow-x-auto">
                  <table className="mt-3 w-full text-left text-sm [&_td]:p-2 [&_th]:p-2">
                    <caption className="sr-only">{company.ticker} facility emissions for {data.year}</caption>
                    <thead><tr><th scope="col">EPA facility</th><th scope="col">Ownership</th><th scope="col">Facility emissions (tCO₂e)</th></tr></thead>
                    <tbody>
                      {company.facilities.map((facility) => (
                        <tr key={facility.facility_id} className="border-t">
                          <td>{facility.name} ({facility.facility_id})</td>
                          <td>{number.format(facility.ownership_percent)}%</td>
                          <td>{number.format(facility.direct_emissions_tco2e)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </details>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
