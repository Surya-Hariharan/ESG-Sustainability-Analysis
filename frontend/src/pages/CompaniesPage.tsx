import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import PageContent from '@/components/PageContent';
import QueryStatus from '@/components/QueryStatus';
import { TierBadge } from '@/components/Charts';
import { Input } from '@/components/ui/input';
import { api } from '@/services/apiClient';

const PAGE = 50;

export default function CompaniesPage() {
  const companies = useQuery({ queryKey: ['companies'], queryFn: api.companies });
  const [query, setQuery] = useState('');
  const [sector, setSector] = useState('');
  const [onlyUnrated, setOnlyUnrated] = useState(false);
  const [limit, setLimit] = useState(PAGE);

  const sectors = useMemo(() => [...new Set(companies.data?.map((c) => c.sector))].sort(), [companies.data]);
  const rows = useMemo(() => {
    const q = query.trim().toLowerCase();
    const matches = (companies.data ?? []).filter((c) =>
      (!q || c.symbol.toLowerCase().includes(q) || c.name.toLowerCase().includes(q))
      && (!sector || c.sector === sector)
      && (!onlyUnrated || !c.rated));
    // Screening view: riskiest unrated companies first.
    return onlyUnrated ? [...matches].sort((a, b) => b.predicted - a.predicted) : matches;
  }, [companies.data, query, sector, onlyUnrated]);

  return (
    <PageContent
      title="Companies"
      description="Provider score next to the model's estimate. For rated companies the estimate is out-of-fold: the model never saw that company during training, so the gap is an honest error."
    >
      <div className="flex flex-wrap items-center gap-3">
        <Input className="max-w-xs" placeholder="Search symbol or name" aria-label="Search companies"
          value={query} onChange={(e) => { setQuery(e.target.value); setLimit(PAGE); }} />
        <select aria-label="Sector" value={sector} onChange={(e) => { setSector(e.target.value); setLimit(PAGE); }}
          className="h-11 rounded-lg border border-input/60 bg-background px-3 text-sm">
          <option value="">All sectors</option>
          {sectors.map((s) => <option key={s}>{s}</option>)}
        </select>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={onlyUnrated} onChange={(e) => { setOnlyUnrated(e.target.checked); setLimit(PAGE); }} />
          Only unrated (riskiest first)
        </label>
        {companies.data && <span className="text-sm text-muted-foreground">{rows.length} companies</span>}
      </div>

      {(companies.isPending || companies.error) && <QueryStatus error={companies.error?.message} onRetry={() => companies.refetch()} />}
      {companies.data && (
        <div className="surface overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="border-b border-border text-left text-muted-foreground">
              <tr>
                <th className="px-4 py-3 font-medium">Company</th>
                <th className="px-4 py-3 font-medium">Sector · industry</th>
                <th className="px-4 py-3 text-right font-medium">Provider score</th>
                <th className="px-4 py-3 text-right font-medium">Model estimate</th>
                <th className="px-4 py-3 text-right font-medium">Error</th>
              </tr>
            </thead>
            <tbody>
              {rows.slice(0, limit).map((c) => (
                <tr key={c.symbol} className="border-b border-border/60 last:border-0">
                  <td className="px-4 py-3"><span className="font-semibold">{c.symbol}</span><span className="block text-xs text-muted-foreground">{c.name}</span></td>
                  <td className="px-4 py-3">{c.sector}<span className="block text-xs text-muted-foreground">{c.industry}</span></td>
                  <td className="px-4 py-3 text-right tabular-nums">
                    {c.rated ? <span className="inline-flex items-center gap-2">{c.actual?.toFixed(1)} <TierBadge tier={c.actual_tier} /></span>
                      : <span className="text-muted-foreground">Not rated</span>}
                  </td>
                  <td className="px-4 py-3 text-right tabular-nums">
                    <span className="inline-flex items-center gap-2">
                      {!c.rated && <span className="rounded-full border border-primary/40 px-2 py-0.5 text-xs text-primary">Estimated</span>}
                      {c.predicted.toFixed(1)} <TierBadge tier={c.predicted_tier} />
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right tabular-nums text-muted-foreground">
                    {c.residual === null ? '—' : `${c.residual > 0 ? '+' : ''}${c.residual.toFixed(1)}`}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {rows.length > limit && (
            <div className="p-4 text-center">
              <button type="button" className="text-sm font-medium text-primary hover:underline" onClick={() => setLimit(limit + PAGE)}>
                Show more ({rows.length - limit} remaining)
              </button>
            </div>
          )}
        </div>
      )}
    </PageContent>
  );
}
