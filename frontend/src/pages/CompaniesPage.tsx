import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import PageContent from '@/components/PageContent';
import QueryStatus from '@/components/QueryStatus';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { api, type ApiError, type Company, type CompanyDetail } from '@/services/apiClient';

const riskScore = (value: number | null) => value === null ? 'Unavailable' : value.toFixed(1);

export default function CompaniesPage() {
  const [input, setInput] = useState('');
  const [search, setSearch] = useState('');
  const [symbol, setSymbol] = useState<string>();
  const companies = useQuery<Company[], ApiError>({
    queryKey: ['companies', search],
    queryFn: ({ signal }) => search ? api.searchCompanies(search, signal) : api.getTopCompanies(signal),
  });
  const detail = useQuery<CompanyDetail, ApiError>({
    queryKey: ['company', symbol],
    queryFn: ({ signal }) => api.getCompanyDetail(symbol ?? '', signal),
    enabled: Boolean(symbol),
  });

  return (
    <PageContent title="Companies" description="Search the snapshot by company name or ticker. Lower total scores indicate lower reported ESG risk.">
      <form className="flex flex-wrap items-end gap-2" onSubmit={(event) => {
        event.preventDefault();
        setSearch(input.trim());
        setSymbol(undefined);
      }}>
        <div className="w-full sm:max-w-sm">
          <label htmlFor="company-search" className="mb-1 block text-sm font-medium">Company name or ticker</label>
          <Input id="company-search" type="search" maxLength={100} value={input} onChange={(event) => setInput(event.target.value)} />
        </div>
        <Button type="submit">Search</Button>
        {search && <Button type="button" variant="outline" onClick={() => { setInput(''); setSearch(''); setSymbol(undefined); }}>Clear</Button>}
      </form>

      {symbol && (
        <section className="space-y-3 rounded-lg border border-border bg-card p-4" aria-labelledby="company-detail-title">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 id="company-detail-title" className="text-lg font-semibold">{detail.data?.name ?? symbol}</h2>
            <Button variant="ghost" size="sm" onClick={() => setSymbol(undefined)}>Close details</Button>
          </div>
          {detail.isPending && <QueryStatus />}
          {detail.error && <QueryStatus error={detail.error.message} onRetry={() => void detail.refetch()} />}
          {detail.data && (
            <dl className="grid grid-cols-2 gap-4 text-sm sm:grid-cols-4">
              <div><dt className="text-muted-foreground">Risk level</dt><dd>{detail.data.esg_risk_level ?? 'Unavailable'}</dd></div>
              <div><dt className="text-muted-foreground">Environmental</dt><dd>{riskScore(detail.data.environment_risk_score)}</dd></div>
              <div><dt className="text-muted-foreground">Social</dt><dd>{riskScore(detail.data.social_risk_score)}</dd></div>
              <div><dt className="text-muted-foreground">Governance</dt><dd>{riskScore(detail.data.governance_risk_score)}</dd></div>
            </dl>
          )}
        </section>
      )}

      {companies.isPending && <QueryStatus />}
      {companies.error && <QueryStatus error={companies.error.message} onRetry={() => void companies.refetch()} />}
      {companies.data?.length === 0 && <p role="status">No matching companies.</p>}
      {Boolean(companies.data?.length) && (
        <Table>
          <caption className="sr-only">{search ? 'Company search results' : 'Companies ranked by reported ESG risk'}</caption>
          <TableHeader><TableRow>
            <TableHead>Ticker</TableHead><TableHead>Company</TableHead><TableHead>Sector</TableHead><TableHead>Total ESG risk</TableHead>
          </TableRow></TableHeader>
          <TableBody>{companies.data?.map((company) => (
            <TableRow key={company.symbol}>
              <TableCell>{company.symbol}</TableCell>
              <TableCell><button className="text-left text-primary underline underline-offset-4" type="button" onClick={() => setSymbol(company.symbol)}>{company.name}</button></TableCell>
              <TableCell>{company.sector ?? 'Unavailable'}</TableCell>
              <TableCell>{riskScore(company.total_esg_risk_score)}</TableCell>
            </TableRow>
          ))}</TableBody>
        </Table>
      )}
    </PageContent>
  );
}
