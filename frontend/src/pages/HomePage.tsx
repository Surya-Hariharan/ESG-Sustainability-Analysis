import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { ArrowUpRight } from 'lucide-react';
import QueryStatus from '@/components/QueryStatus';
import { BarList, Panel, Stat } from '@/components/Charts';
import { api } from '@/services/apiClient';

const pct = (v: number) => `${Math.round(v * 100)}%`;

export default function HomePage() {
  const insights = useQuery({ queryKey: ['insights'], queryFn: api.insights });
  const card = useQuery({ queryKey: ['model'], queryFn: api.model });

  const sectorMean = card.data?.candidates.find((c) => c.name === 'Sector mean');
  const chosen = card.data?.candidates.find((c) => c.name === card.data?.model);

  return (
    <div className="relative isolate">
      <div className="ambient" aria-hidden="true" />
      <section className="mx-auto max-w-screen-xl px-4 pb-10 pt-12 sm:px-8 sm:pt-20 lg:px-12" aria-labelledby="landing-title">
        <p className="eyebrow fade-up mb-6">S&amp;P 500 ESG risk snapshot · cold-start estimation</p>
        <h1 id="landing-title" className="fade-up delay-1 max-w-[16ch] text-[clamp(2.6rem,6vw,5.5rem)] font-semibold leading-[0.95] tracking-[-0.05em]">
          Estimate ESG risk for <span className="gradient-text">unrated companies.</span>
        </h1>
        <p className="fade-up delay-2 mt-6 max-w-2xl text-base text-muted-foreground sm:text-lg">
          {insights.data
            ? `${insights.data.coverage.unrated} of ${insights.data.coverage.companies} companies in the snapshot have no ESG risk rating.`
            : 'Many companies have no ESG risk rating.'}{' '}
          This project trains a model that estimates a company's Total ESG Risk score from public profile data
          (sector, industry, size and business description) and checks whether it beats simply using the sector average.
        </p>
        <div className="fade-up delay-3 mt-8 flex flex-wrap gap-x-6 gap-y-4">
          <Link to="/predictor" className="inline-flex items-center gap-2 rounded-full bg-primary px-6 py-3 text-sm font-semibold text-primary-foreground transition hover:-translate-y-0.5 hover:bg-primary/90">
            Try the estimator <ArrowUpRight className="size-4" aria-hidden="true" />
          </Link>
          <Link to="/model" className="self-center text-sm font-medium underline decoration-border underline-offset-[5px] hover:text-primary">How the model was evaluated</Link>
        </div>
      </section>

      <div className="mx-auto max-w-screen-xl space-y-6 px-4 pb-16 sm:px-8 lg:px-12">
        {(insights.isPending || insights.error) && (
          <QueryStatus error={insights.error?.message} onRetry={() => insights.refetch()} />
        )}
        {insights.data && (
          <>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Stat label="Companies" value={insights.data.coverage.companies} note={`${insights.data.coverage.sectors} sectors · ${insights.data.coverage.industries} industries`} />
              <Stat label="Rated / unrated" value={`${insights.data.coverage.rated} / ${insights.data.coverage.unrated}`} note="Unrated companies get a model estimate" />
              <Stat label="Average risk score" value={insights.data.average_score.toFixed(1)} note="Lower is better · Low ≤ 20, Medium ≤ 30, High > 30" />
              <Stat
                label="Model error (MAE)"
                value={chosen ? `${chosen.mae.mean.toFixed(2)} pts` : '—'}
                note={chosen && sectorMean && card.data
                  ? `${pct(card.data.improvement_vs_sector_mean)} lower than the sector average (${sectorMean.mae.mean.toFixed(2)})`
                  : undefined}
              />
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              <Panel title="Risk differs most by sector" note="Mean Total ESG Risk score of rated companies. Sector alone explains about a third of the variation.">
                <BarList bars={insights.data.by_sector.map((s) => ({ label: s.sector, value: s.mean, hint: `${s.count} rated, ${s.unrated} unrated` }))} />
              </Panel>

              <Panel title="What drives each sector's score" note="Average environmental, social and governance components.">
                <ul className="space-y-2.5">
                  {insights.data.by_sector.map((s) => {
                    const total = s.environment + s.social + s.governance;
                    const max = Math.max(...insights.data.by_sector.map((x) => x.environment + x.social + x.governance));
                    return (
                      <li key={s.sector} className="grid grid-cols-[minmax(7rem,11rem)_1fr] items-center gap-3 text-sm">
                        <span className="truncate">{s.sector}</span>
                        <span className="flex h-2.5 overflow-hidden rounded-full bg-muted" style={{ width: `${(total / max) * 100}%` }}
                          title={`E ${s.environment.toFixed(1)} · S ${s.social.toFixed(1)} · G ${s.governance.toFixed(1)}`}>
                          <span className="bg-primary" style={{ width: `${(s.environment / total) * 100}%` }} />
                          <span className="bg-primary/55" style={{ width: `${(s.social / total) * 100}%` }} />
                          <span className="bg-primary/25" style={{ width: `${(s.governance / total) * 100}%` }} />
                        </span>
                      </li>
                    );
                  })}
                </ul>
                <p className="mt-4 flex gap-4 text-xs text-muted-foreground">
                  <span><span className="mr-1.5 inline-block size-2.5 rounded-sm bg-primary" />Environmental</span>
                  <span><span className="mr-1.5 inline-block size-2.5 rounded-sm bg-primary/55" />Social</span>
                  <span><span className="mr-1.5 inline-block size-2.5 rounded-sm bg-primary/25" />Governance</span>
                </p>
              </Panel>

              <Panel title="Controversies track higher risk" note="Mean risk score by controversy level (0 = none, 5 = severe). Number of companies in brackets.">
                <BarList bars={Object.entries(insights.data.risk_by_controversy).map(([level, value]) => ({
                  label: `Level ${level} (${insights.data.controversy_counts[level] ?? 0})`, value,
                }))} />
              </Panel>

              <Panel title="Company size barely matters" note="Mean risk score by employee-count quartile. Size is a weak signal on its own.">
                <BarList bars={Object.entries(insights.data.risk_by_size).map(([label, value]) => ({ label, value }))} />
                <p className="mt-6 text-sm text-muted-foreground">
                  Tier mix of rated companies:{' '}
                  {Object.entries(insights.data.tier_counts).map(([tier, n]) => `${tier} ${n}`).join(' · ')}
                </p>
              </Panel>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
