import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import PageContent from '@/components/PageContent';
import QueryStatus from '@/components/QueryStatus';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { api, type ApiError, type ControversyCompany } from '@/services/apiClient';

export default function ControversiesPage() {
  const [input, setInput] = useState('4');
  const [minimum, setMinimum] = useState(4);
  const controversies = useQuery<ControversyCompany[], ApiError>({
    queryKey: ['controversies', minimum],
    queryFn: ({ signal }) => api.getControversies(minimum, signal),
  });

  return (
    <PageContent title="Controversies" description="Filter by the score in the loaded data. The historical ESG snapshot uses a 1–5 scale.">
      <form className="flex flex-wrap items-end gap-2" onSubmit={(event) => { event.preventDefault(); setMinimum(Number(input)); }}>
        <div>
          <label htmlFor="controversy-minimum" className="mb-1 block text-sm font-medium">Minimum controversy score</label>
          <Input id="controversy-minimum" type="number" min={0} max={100} step="any" required value={input} onChange={(event) => setInput(event.target.value)} />
        </div>
        <Button type="submit">Apply</Button>
      </form>
      {controversies.isPending && <QueryStatus />}
      {controversies.error && <QueryStatus error={controversies.error.message} onRetry={() => void controversies.refetch()} />}
      {controversies.data?.length === 0 && <p role="status">No companies meet this threshold.</p>}
      {Boolean(controversies.data?.length) && (
        <Table>
          <caption className="sr-only">Company controversy scores</caption>
          <TableHeader><TableRow>
            <TableHead>Company</TableHead><TableHead>Ticker</TableHead><TableHead>Score</TableHead><TableHead>Recorded level</TableHead>
          </TableRow></TableHeader>
          <TableBody>{controversies.data?.map((company) => (
            <TableRow key={company.symbol}>
              <TableCell>{company.name}</TableCell><TableCell>{company.symbol}</TableCell>
              <TableCell>{company.controversy_score}</TableCell><TableCell>{company.controversy_level ?? 'Unavailable'}</TableCell>
            </TableRow>
          ))}</TableBody>
        </Table>
      )}
    </PageContent>
  );
}
