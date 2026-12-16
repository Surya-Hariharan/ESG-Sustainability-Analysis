import { AlertCircle, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';

export default function QueryStatus({ error, onRetry }: { error?: string; onRetry?: () => void }) {
  const Icon = error ? AlertCircle : Loader2;
  return (
    <div role="status" className="flex flex-wrap items-center gap-3 text-sm text-muted-foreground">
      <Icon className={error ? 'size-4 text-destructive' : 'size-4 animate-spin'} aria-hidden="true" />
      <span>{error ?? 'Loading data…'}</span>
      {error && onRetry && <Button variant="outline" size="sm" onClick={onRetry}>Retry</Button>}
    </div>
  );
}
