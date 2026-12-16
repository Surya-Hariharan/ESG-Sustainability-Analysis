import { useMutation, useQuery } from '@tanstack/react-query';
import { AlertCircle, Info, Loader2, ShieldCheck } from 'lucide-react';
import PageContent from '@/components/PageContent';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { api, type RiskInputs, type RiskTier } from '@/services/apiClient';

const fields = [
  { name: 'environment_risk_score', label: 'Environmental risk score', min: 0, max: 100, step: 'any' },
  { name: 'social_risk_score', label: 'Social risk score', min: 0, max: 100, step: 'any' },
  { name: 'governance_risk_score', label: 'Governance risk score', min: 0, max: 100, step: 'any' },
  { name: 'controversy_score', label: 'Controversy score (1–5)', min: 1, max: 5, step: 'any' },
  { name: 'full_time_employees', label: 'Full-time employees', min: 0, max: 2_147_483_647, step: '1' },
] as const satisfies readonly { name: keyof RiskInputs; label: string; min: number; max: number; step: string }[];
const tiers: RiskTier[] = ['Low', 'Medium', 'High'];
const percent = new Intl.NumberFormat('en-US', { style: 'percent', maximumFractionDigits: 1 });

export default function RiskAssessmentPage() {
  const prediction = useMutation({ mutationFn: api.predictRisk });
  const model = useQuery({
    queryKey: ['prediction-model'],
    queryFn: ({ signal }) => api.getPredictionStatus(signal),
    staleTime: 0,
  });
  const available = model.data?.status === 'loaded';
  return (
    <PageContent
      title="ESG risk assessment"
      description="Use reported company measures to estimate a historical ESG rating tier."
    >
      {!available && (
        <div className="flex max-w-2xl flex-wrap items-center justify-between gap-4 rounded-xl border border-border bg-muted/60 p-4 text-sm">
          <p role="status" className="flex items-center gap-2"><Info className="size-4 shrink-0" aria-hidden="true" />
            {model.isFetching ? 'Checking model availability…' : model.isError
              ? 'Could not check model availability.'
              : 'Risk estimates are unavailable until a compatible model is installed.'}
          </p>
          {!model.isFetching && <Button type="button" variant="outline" size="sm" onClick={() => void model.refetch()}>Check again</Button>}
        </div>
      )}
      <form
        className="surface fade-up delay-1 max-w-2xl space-y-6 p-6 sm:p-8"
        onSubmit={(event) => {
          event.preventDefault();
          if (!available || prediction.isPending) return;
          const form = new FormData(event.currentTarget);
          const inputs: RiskInputs = {
            environment_risk_score: Number(form.get('environment_risk_score')),
            social_risk_score: Number(form.get('social_risk_score')),
            governance_risk_score: Number(form.get('governance_risk_score')),
            controversy_score: Number(form.get('controversy_score')),
            full_time_employees: Number(form.get('full_time_employees')),
          };
          prediction.mutate(inputs);
        }}
        onChange={() => {
          if (prediction.data || prediction.error) prediction.reset();
        }}
      >
        <fieldset disabled={prediction.isPending} className="grid gap-5 sm:grid-cols-2">
          <legend className="mb-4 text-lg font-semibold tracking-tight">Reported inputs</legend>
          {fields.map(({ name, label, min, max, step }) => (
            <div className="space-y-1.5" key={name}>
              <label htmlFor={name} className="block text-sm font-medium text-foreground/90">{label}</label>
              <Input id={name} name={name} type="number" min={min} max={max} step={step} required />
            </div>
          ))}
        </fieldset>
        <Button type="submit" disabled={!available || prediction.isPending}>
          {prediction.isPending ? <><Loader2 className="size-4 animate-spin" aria-hidden="true" />Estimating…</> : <><ShieldCheck className="size-4" aria-hidden="true" />Estimate rating</>}
        </Button>
        {prediction.error && <p role="alert" className="flex items-start gap-2 text-sm text-destructive"><AlertCircle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />{prediction.error.message}</p>}
        {prediction.data && (
          <section className="space-y-4 border-t border-border pt-6" aria-live="polite" aria-label="Estimated rating">
            <p className="fade-up text-lg">Estimated tier <strong className="gradient-text text-2xl tracking-tight">{prediction.data.risk_level}</strong></p>
            <dl className="space-y-3 text-sm">
              {tiers.map((tier) => (
                <div key={tier}>
                  <div className="mb-1 flex justify-between">
                    <dt className="text-muted-foreground">{tier}</dt>
                    <dd className="font-medium">{percent.format(prediction.data.probabilities[tier])}</dd>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-muted" aria-hidden="true">
                    <div
                      className={tier === prediction.data.risk_level ? 'h-full rounded-full bg-primary transition-all duration-700' : 'h-full rounded-full bg-primary/35 transition-all duration-700'}
                      style={{ width: `${Math.max(0, Math.min(1, prediction.data.probabilities[tier])) * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </dl>
            <p className="text-xs text-muted-foreground">These are model probabilities for the three rating tiers. They do not measure future ESG events.</p>
          </section>
        )}
      </form>
    </PageContent>
  );
}
