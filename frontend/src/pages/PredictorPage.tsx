import { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { AlertCircle, Loader2, Sparkles } from 'lucide-react';
import PageContent from '@/components/PageContent';
import QueryStatus from '@/components/QueryStatus';
import { TierBadge } from '@/components/Charts';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { api } from '@/services/apiClient';

const selectClass = 'h-11 w-full rounded-lg border border-input/60 bg-background px-3 text-sm';
const SCALE = 50;
/** Position on the 0–SCALE track as a clamped percentage. */
const at = (v: number) => `${Math.min(Math.max(v / SCALE, 0), 1) * 100}%`;

export default function PredictorPage() {
  const insights = useQuery({ queryKey: ['insights'], queryFn: api.insights });
  const predict = useMutation({ mutationFn: api.predict });
  const [sector, setSector] = useState('');
  const industries = sector ? insights.data?.industries[sector] ?? [] : [];
  const result = predict.data;

  return (
    <PageContent
      title="ESG risk estimator"
      description="Describe a company the way a public profile would. The model returns an estimated Total ESG Risk score, an 80% range and the matching tier."
    >
      {(insights.isPending || insights.error) && <QueryStatus error={insights.error?.message} onRetry={() => insights.refetch()} />}
      {insights.data && (
        <div className="grid gap-6 lg:grid-cols-[1.2fr_1fr]">
          <form
            className="surface space-y-5 p-6 sm:p-8"
            onSubmit={(event) => {
              event.preventDefault();
              const form = new FormData(event.currentTarget);
              const employees = String(form.get('employees') ?? '').trim();
              predict.mutate({
                sector: String(form.get('sector')),
                industry: String(form.get('industry')),
                employees: employees ? Number(employees) : null,
                description: String(form.get('description')),
              });
            }}
          >
            <fieldset disabled={predict.isPending} className="grid gap-5 sm:grid-cols-2">
              <label className="space-y-1.5 text-sm font-medium">
                <span>Sector</span>
                <select name="sector" required className={selectClass} value={sector} onChange={(e) => setSector(e.target.value)}>
                  <option value="" disabled>Choose a sector</option>
                  {Object.keys(insights.data.industries).filter((s) => s !== 'Unknown').map((s) => <option key={s}>{s}</option>)}
                </select>
              </label>
              <label className="space-y-1.5 text-sm font-medium">
                <span>Industry</span>
                <select name="industry" required className={selectClass} disabled={!sector} key={sector} defaultValue="">
                  <option value="" disabled>{sector ? 'Choose an industry' : 'Choose a sector first'}</option>
                  {industries.map((i) => <option key={i}>{i}</option>)}
                </select>
              </label>
              <label className="space-y-1.5 text-sm font-medium sm:col-span-2">
                <span>Full-time employees <span className="font-normal text-muted-foreground">(optional)</span></span>
                <Input name="employees" type="number" min={0} step={1} placeholder="e.g. 25000" />
              </label>
              <label className="space-y-1.5 text-sm font-medium sm:col-span-2">
                <span>Business description</span>
                <textarea name="description" required minLength={20} maxLength={5000} rows={6}
                  placeholder="What the company makes or does, its segments and its customers."
                  className="w-full rounded-lg border border-input/60 bg-background px-3.5 py-2.5 text-sm" />
              </label>
            </fieldset>
            <Button type="submit" disabled={predict.isPending}>
              {predict.isPending
                ? <><Loader2 className="size-4 animate-spin" aria-hidden="true" />Estimating…</>
                : <><Sparkles className="size-4" aria-hidden="true" />Estimate risk</>}
            </Button>
            {predict.error && (
              <p role="alert" className="flex items-start gap-2 text-sm text-destructive">
                <AlertCircle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />{predict.error.message}
              </p>
            )}
          </form>

          <section className="surface p-6 sm:p-8" aria-live="polite" aria-label="Estimate">
            {!result ? (
              <p className="text-sm text-muted-foreground">Your estimate will appear here. Lower scores mean lower ESG risk: Low ≤ 20, Medium ≤ 30, High above 30.</p>
            ) : (
              <div className="fade-up space-y-6">
                <div>
                  <p className="text-sm text-muted-foreground">Estimated Total ESG Risk</p>
                  <p className="mt-1 flex items-center gap-3 text-5xl font-semibold tracking-tight">{result.score.toFixed(1)} <TierBadge tier={result.tier} /></p>
                  <p className="mt-2 text-sm text-muted-foreground">80% range {result.low.toFixed(1)} – {result.high.toFixed(1)}</p>
                </div>
                <div className="relative h-3 rounded-full bg-gradient-to-r from-[hsl(var(--tier-low)/0.35)] via-[hsl(var(--tier-medium)/0.35)] to-[hsl(var(--tier-high)/0.35)]">
                  <span className="absolute inset-y-0 rounded-full bg-primary/30" style={{ left: at(result.low), right: `calc(100% - ${at(result.high)})` }} />
                  <span className="absolute -inset-y-1.5 w-1 rounded bg-primary" style={{ left: at(result.score) }} />
                  {result.sector_average !== null && (
                    <span className="absolute -inset-y-1.5 w-0.5 bg-foreground/60" style={{ left: at(result.sector_average) }} title="Sector average" />
                  )}
                </div>
                <div className="relative h-4 text-xs text-muted-foreground">{[0, 20, 30, SCALE].map((v) => <span key={v} className="absolute -translate-x-1/2 first:translate-x-0 last:-translate-x-full" style={{ left: at(v) }}>{v}</span>)}</div>
                {result.sector_average !== null && (
                  <p className="text-sm">
                    The rated {sector} average is <strong>{result.sector_average.toFixed(1)}</strong>; this estimate is{' '}
                    <strong>{Math.abs(result.score - result.sector_average).toFixed(1)} points {result.score >= result.sector_average ? 'higher' : 'lower'}</strong>.
                  </p>
                )}
                <p className="text-xs text-muted-foreground">A screening estimate of where a rating provider would likely place this profile, not a rating or a forecast.</p>
              </div>
            )}
          </section>
        </div>
      )}
    </PageContent>
  );
}
