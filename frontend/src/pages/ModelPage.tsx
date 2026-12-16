import { useQuery } from '@tanstack/react-query';
import PageContent from '@/components/PageContent';
import QueryStatus from '@/components/QueryStatus';
import { BarList, Panel, Stat } from '@/components/Charts';
import { api } from '@/services/apiClient';

const pct = (v: number) => `${Math.round(v * 100)}%`;
const featureLabels: Record<string, string> = {
  sector: 'Sector', industry: 'Industry', description: 'Business description', employees: 'Employee count',
};

export default function ModelPage() {
  const card = useQuery({ queryKey: ['model'], queryFn: api.model });
  if (!card.data) {
    return <PageContent title="Model"><QueryStatus error={card.error?.message} onRetry={() => card.refetch()} /></PageContent>;
  }
  const m = card.data;
  const chosen = m.candidates.find((c) => c.name === m.model)!;
  const sectorMean = m.candidates.find((c) => c.name === 'Sector mean')!;

  return (
    <PageContent title="Model card" description={m.problem}>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Selected model" value={<span className="text-2xl">{m.model}</span>}
          note={Object.entries(m.hyperparameters).map(([k, v]) => `${k} = ${v}`).join(', ') || 'No tuning'} />
        <Stat label="Mean absolute error" value={`${chosen.mae.mean.toFixed(2)} ± ${chosen.mae.std.toFixed(2)}`}
          note={`Sector average: ${sectorMean.mae.mean.toFixed(2)} · ${pct(m.improvement_vs_sector_mean)} lower error`} />
        <Stat label="R²" value={chosen.r2.mean.toFixed(2)} note={`Sector average: ${sectorMean.r2.mean.toFixed(2)}`} />
        <Stat label={`${pct(m.interval.level)} prediction range`} value={`${m.interval.low.toFixed(1)} / +${m.interval.high.toFixed(1)}`}
          note={`10th–90th percentile of out-of-fold errors · ${pct(m.interval.coverage)} coverage on held-out folds`} />
      </div>

      {!m.beats_sector_baseline && (
        <p role="alert" className="rounded-xl border border-destructive/40 p-4 text-sm text-destructive">
          No learned model beat the naive baselines on this data. The selected predictor is a baseline.
        </p>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Baselines vs models" note="Cross-validated mean absolute error (lower is better). The line marks the sector-average baseline.">
          <BarList
            format={(v) => v.toFixed(2)}
            bars={m.candidates.map((c) => ({
              label: c.name, value: c.mae.mean, highlight: c.name === m.model, marker: sectorMean.mae.mean,
              hint: `R² ${c.r2.mean.toFixed(2)} · RMSE ${c.rmse.mean.toFixed(2)}`,
            }))}
          />
          <p className="mt-5 text-xs text-muted-foreground">{m.validation}</p>
        </Panel>

        <Panel title="Which inputs matter" note="Permutation importance on held-out folds: how much the error grows (points) when one input is shuffled.">
          <BarList format={(v) => `+${Math.max(v, 0).toFixed(2)}`}
            bars={Object.entries(m.feature_importance).map(([k, v]) => ({ label: featureLabels[k] ?? k, value: Math.max(v, 0) }))} />
        </Panel>

        <Panel title="Risk tier from the estimate" note={`Accuracy ${pct(m.tier_metrics.accuracy)} · macro-F1 ${m.tier_metrics.macro_f1.toFixed(2)} · High-risk recall ${pct(m.tier_metrics.high_recall)}`}>
          <table className="w-full text-center text-sm">
            <thead>
              <tr className="text-muted-foreground">
                <th className="p-2 text-left font-medium">Actual ↓ / Predicted →</th>
                {m.tier_metrics.labels.map((l) => <th key={l} className="p-2 font-medium">{l}</th>)}
              </tr>
            </thead>
            <tbody>
              {m.tier_metrics.confusion_matrix.map((row, i) => {
                const total = row.reduce((a, b) => a + b, 0);
                return (
                  <tr key={i}>
                    <th className="p-2 text-left font-medium">{m.tier_metrics.labels[i]}</th>
                    {row.map((n, j) => (
                      <td key={j} className="p-1">
                        <span className="block rounded-md py-2 tabular-nums"
                          style={{ background: `hsl(var(--primary) / ${total ? (n / total) * 0.6 : 0})` }}>{n}</span>
                      </td>
                    ))}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </Panel>

        <Panel title="Error by sector" note="Model MAE per sector; the line is the sector-average baseline's MAE.">
          <BarList format={(v) => v.toFixed(2)}
            bars={m.error_by_sector.map((s) => ({ label: `${s.sector} (${s.count})`, value: s.mae, marker: s.sector_mean_mae, highlight: s.mae < s.sector_mean_mae }))} />
        </Panel>

        <Panel title="Description terms linked to risk" note="Largest Ridge coefficients on business-description words, after accounting for sector and industry. With 430 companies some terms reflect a single company (e.g. a place name), so read them as hints, not rules.">
          <div className="grid gap-6 sm:grid-cols-2">
            {(['higher_risk', 'lower_risk'] as const).map((key) => (
              <div key={key}>
                <h3 className="mb-2 text-sm font-semibold">{key === 'higher_risk' ? 'Higher risk' : 'Lower risk'}</h3>
                <div className="flex flex-wrap gap-1.5">
                  {m.top_terms[key].map((t) => (
                    <span key={t.term} className="rounded-full bg-muted px-2.5 py-1 text-xs" title={`weight ${t.weight}`}>{t.term}</span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </Panel>

        <Panel title="Inputs and limits">
          <ul className="list-disc space-y-2 pl-5 text-sm text-muted-foreground">
            <li>Inputs: {m.features.map((f) => featureLabels[f] ?? f).join(', ')}.</li>
            <li>Never used (the provider's own outputs, so they would leak the answer): E/S/G component scores, risk percentile, risk level, controversy level and score.</li>
            <li>Trained on {m.data.rated} rated companies from one snapshot. It estimates where a provider would likely rate a company; it does not forecast future events.</li>
            <li>Estimates are pulled toward the average, so the model under-calls High-risk companies (recall {pct(m.tier_metrics.high_recall)}). Treat a Medium estimate near 30 as a possible High.</li>
            <li>Trained {new Date(m.trained_at).toLocaleString()} with scikit-learn {m.sklearn_version}.</li>
          </ul>
        </Panel>
      </div>
    </PageContent>
  );
}
