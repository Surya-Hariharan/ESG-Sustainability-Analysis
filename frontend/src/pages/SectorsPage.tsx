import { useQuery } from '@tanstack/react-query';
import PageContent from '@/components/PageContent';
import QueryStatus from '@/components/QueryStatus';
import UtilityPeerComparison from '@/components/UtilityPeerComparison';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';
import { api, type ApiError, type SectorAverage } from '@/services/apiClient';

export default function SectorsPage() {
  const sectors = useQuery<SectorAverage[], ApiError>({
    queryKey: ['sector-averages'],
    queryFn: ({ signal }) => api.getSectorAverages(signal),
  });

  return (
    <PageContent title="Sectors" description="Compare recorded ESG risk by sector and review reported emissions for U.S. utilities.">
      <UtilityPeerComparison />
      <section className="space-y-3" aria-labelledby="sector-averages">
        <h2 id="sector-averages" className="text-xl font-semibold">Sector risk averages</h2>
        {sectors.isPending && <QueryStatus />}
        {sectors.error && <QueryStatus error={sectors.error.message} onRetry={() => void sectors.refetch()} />}
        {sectors.data?.length === 0 && <p>No sector measurements are available.</p>}
        {Boolean(sectors.data?.length) && (
          <Table>
            <caption className="sr-only">Sector average ESG risk scores</caption>
            <TableHeader><TableRow>
              <TableHead>Sector</TableHead><TableHead>Average risk score</TableHead><TableHead>Scored companies</TableHead>
            </TableRow></TableHeader>
            <TableBody>{sectors.data?.map((sector) => (
              <TableRow key={sector.sector}>
                <TableCell>{sector.sector}</TableCell><TableCell>{sector.avg_esg_score.toFixed(1)}</TableCell><TableCell>{sector.company_count}</TableCell>
              </TableRow>
            ))}</TableBody>
          </Table>
        )}
      </section>
    </PageContent>
  );
}
