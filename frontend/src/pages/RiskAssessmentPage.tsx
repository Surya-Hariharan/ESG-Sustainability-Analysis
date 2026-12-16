import { useMutation } from '@tanstack/react-query';
import { AlertCircle, Info, Loader2, ShieldCheck } from 'lucide-react';
import PageContent from '@/components/PageContent';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { api, type RiskInputs } from '@/services/apiClient';

const fields = [
  { name: 'environment_risk_score', label: 'Environmental risk score' },
  { name: 'social_risk_score', label: 'Social risk score' },
  { name: 'governance_risk_score', label: 'Governance risk score' },
] as const satisfies readonly { name: keyof RiskInputs; label: string }[];

export default function RiskAssessmentPage() {
  const estimate = useMutation({ mutationFn: api.estimateRating });
  return (
    <PageContent
      title="ESG rating tier"
      description="Rebuild the provider's rating tier from its three component scores."
    >
      <p className="flex max-w-2xl items-start gap-2 rounded-xl border border-border bg-muted/60 p-4 text-sm">
        <Info className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
        In the source snapshot the total score equals environmental + social + governance, and the tier is a
        threshold on that total: Low up to 20, Medium up to 30, High above 30. This is a fixed rule, not a
        learned model, and it does not forecast future ESG events.
      </p>
      <form
        className="surface fade-up delay-1 max-w-2xl space-y-6 p-6 sm:p-8"
        onSubmit={(event) => {
          event.preventDefault();
          if (estimate.isPending) return;
          const form = new FormData(event.currentTarget);
          estimate.mutate({
            environment_risk_score: Number(form.get('environment_risk_score')),
            social_risk_score: Number(form.get('social_risk_score')),
            governance_risk_score: Number(form.get('governance_risk_score')),
          });
        }}
        onChange={() => {
          if (estimate.data || estimate.error) estimate.reset();
        }}
      >
        <fieldset disabled={estimate.isPending} className="grid gap-5 sm:grid-cols-3">
          <legend className="mb-4 text-lg font-semibold tracking-tight">Component scores (0–100)</legend>
          {fields.map(({ name, label }) => (
            <div className="space-y-1.5" key={name}>
              <label htmlFor={name} className="block text-sm font-medium text-foreground/90">{label}</label>
              <Input id={name} name={name} type="number" min={0} max={100} step="any" required />
            </div>
          ))}
        </fieldset>
        <Button type="submit" disabled={estimate.isPending}>
          {estimate.isPending
            ? <><Loader2 className="size-4 animate-spin" aria-hidden="true" />Calculating…</>
            : <><ShieldCheck className="size-4" aria-hidden="true" />Find tier</>}
        </Button>
        {estimate.error && (
          <p role="alert" className="flex items-start gap-2 text-sm text-destructive">
            <AlertCircle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />{estimate.error.message}
          </p>
        )}
        {estimate.data && (
          <section className="space-y-2 border-t border-border pt-6" aria-live="polite" aria-label="Rating tier">
            <p className="fade-up text-lg">
              Total <strong>{estimate.data.total_score.toFixed(1)}</strong> · tier{' '}
              <strong className="gradient-text text-2xl tracking-tight">{estimate.data.risk_level}</strong>
            </p>
            {estimate.data.near_boundary && (
              <p className="text-sm text-muted-foreground">
                This total is within rounding distance of a tier boundary, so the provider's own label could differ.
              </p>
            )}
          </section>
        )}
      </form>
    </PageContent>
  );
}
