import { useState } from 'react';
import PageContent from '@/components/PageContent';

const metrics = [
  ['environment', 'Environmental performance'],
  ['social', 'Social performance'],
  ['governance', 'Governance performance'],
] as const;

export default function RiskDemoPage() {
  const [scores, setScores] = useState({ environment: 75, social: 68, governance: 82 });
  const average = Math.round((scores.environment + scores.social + scores.governance) / 3);
  const band = average >= 80 ? 'Low' : average >= 60 ? 'Medium' : 'High';

  return (
    <PageContent title="Risk scoring demo" description="Explore a simple average of three performance scores from 0 to 100. Higher performance maps to a lower illustrative risk band.">
      <div className="max-w-xl space-y-6 rounded-lg border border-border bg-card p-5">
        {metrics.map(([key, label]) => (
          <div key={key}>
            <label htmlFor={key} className="mb-1 flex justify-between gap-4 text-sm font-medium">
              {label}<span aria-hidden="true">{scores[key]}</span>
            </label>
            <input id={key} className="w-full accent-primary" type="range" min={0} max={100} value={scores[key]}
              onChange={(event) => setScores({ ...scores, [key]: Number(event.target.value) })} />
          </div>
        ))}
        <output className="block border-t border-border pt-4">
          <span className="block text-sm text-muted-foreground">Illustrative risk band</span>
          <strong className="text-xl">{band}</strong> · average performance score {average}
        </output>
      </div>
    </PageContent>
  );
}
