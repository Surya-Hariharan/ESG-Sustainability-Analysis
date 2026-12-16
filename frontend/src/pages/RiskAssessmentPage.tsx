import { useMutation } from '@tanstack/react-query';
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
  return (
    <PageContent
      title="ESG risk assessment"
      description="Enter the company’s reported risk measures. The model estimates its historical rating tier."
    >
      <form
        className="max-w-xl space-y-5 rounded-lg border border-border bg-card p-5"
        onSubmit={(event) => {
          event.preventDefault();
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
        <fieldset disabled={prediction.isPending} className="grid gap-4 sm:grid-cols-2">
          <legend className="mb-3 font-semibold">Reported inputs</legend>
          {fields.map(({ name, label, min, max, step }) => (
            <div className="space-y-1" key={name}>
              <label htmlFor={name} className="block text-sm font-medium">{label}</label>
              <Input id={name} name={name} type="number" min={min} max={max} step={step} required />
            </div>
          ))}
        </fieldset>
        <Button type="submit" disabled={prediction.isPending}>
          {prediction.isPending ? 'Estimating…' : 'Estimate rating'}
        </Button>
        {prediction.error && <p role="alert" className="text-sm text-destructive">{prediction.error.message}</p>}
        {prediction.data && (
          <section className="space-y-3 border-t border-border pt-4" aria-live="polite" aria-label="Estimated rating">
            <p className="text-lg">Estimated tier <strong>{prediction.data.risk_level}</strong></p>
            <dl className="grid grid-cols-3 gap-3 text-sm">
              {tiers.map((tier) => (
                <div key={tier}>
                  <dt className="text-muted-foreground">{tier}</dt>
                  <dd>{percent.format(prediction.data.probabilities[tier])}</dd>
                </div>
              ))}
            </dl>
            <p className="text-sm text-muted-foreground">These are model probabilities for the three rating tiers. They do not measure future ESG events.</p>
          </section>
        )}
      </form>
    </PageContent>
  );
}
