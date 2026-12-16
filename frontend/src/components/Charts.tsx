import type { ReactNode } from 'react';
import { cn } from '@/lib/utils';
import type { Tier } from '@/services/apiClient';

export function Stat({ label, value, note }: { label: string; value: ReactNode; note?: ReactNode }) {
  return (
    <div className="surface p-5">
      <p className="text-sm text-muted-foreground">{label}</p>
      <p className="mt-2 text-3xl font-semibold tracking-tight">{value}</p>
      {note && <p className="mt-1 text-xs text-muted-foreground">{note}</p>}
    </div>
  );
}

export function Panel({ title, note, children, className }: { title: string; note?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <section className={cn('surface p-6', className)} aria-label={title}>
      <h2 className="text-lg font-semibold">{title}</h2>
      {note && <p className="mt-1 text-sm text-muted-foreground">{note}</p>}
      <div className="mt-5">{children}</div>
    </section>
  );
}

interface Bar { label: string; value: number; hint?: string; highlight?: boolean; marker?: number }

/** Horizontal bars; `marker` draws a thin comparison line (e.g. a baseline). */
export function BarList({ bars, max, format = (v) => v.toFixed(1) }: { bars: Bar[]; max?: number; format?: (v: number) => string }) {
  const top = max ?? Math.max(...bars.flatMap((b) => [b.value, b.marker ?? 0]));
  return (
    <ul className="space-y-2.5">
      {bars.map((bar) => (
        <li key={bar.label} className="grid grid-cols-[minmax(7rem,14rem)_1fr_3.5rem] items-center gap-3 text-sm">
          <span className="truncate" title={bar.label}>{bar.label}</span>
          <span className="relative h-2.5 rounded-full bg-muted">
            <span
              className={cn('absolute inset-y-0 left-0 rounded-full', bar.highlight ? 'bg-primary' : 'bg-primary/45')}
              style={{ width: `${(bar.value / top) * 100}%` }}
            />
            {bar.marker !== undefined && (
              <span className="absolute -inset-y-1 w-0.5 bg-foreground/60" style={{ left: `${(bar.marker / top) * 100}%` }} />
            )}
          </span>
          <span className="text-right tabular-nums" title={bar.hint}>{format(bar.value)}</span>
        </li>
      ))}
    </ul>
  );
}

const tierStyle: Record<Tier, string> = {
  Low: 'bg-[hsl(var(--tier-low)/0.15)] text-[hsl(var(--tier-low))]',
  Medium: 'bg-[hsl(var(--tier-medium)/0.15)] text-[hsl(var(--tier-medium))]',
  High: 'bg-[hsl(var(--tier-high)/0.15)] text-[hsl(var(--tier-high))]',
};

export function TierBadge({ tier }: { tier: Tier | null }) {
  if (!tier) return <span className="text-muted-foreground">—</span>;
  return <span className={cn('rounded-full px-2.5 py-0.5 text-xs font-semibold', tierStyle[tier])}>{tier}</span>;
}
