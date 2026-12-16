import { Button } from '@/components/ui/button';

export default function QueryStatus({ error, onRetry }: { error?: string; onRetry?: () => void }) {
  return (
    <div role="status" className="flex flex-wrap items-center gap-3 text-sm text-muted-foreground">
      <span>{error ?? 'Loading data…'}</span>
      {error && onRetry && <Button variant="outline" size="sm" onClick={onRetry}>Retry</Button>}
    </div>
  );
}
