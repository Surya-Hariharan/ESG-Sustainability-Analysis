import { ArrowLeft } from 'lucide-react';
import { Link } from 'react-router-dom';
import PageContent from '@/components/PageContent';

export default function NotFoundPage() {
  return (
    <PageContent title="Page not found" description="The page you're looking for doesn't exist or has moved.">
      <Link className="inline-flex items-center gap-2 text-sm font-medium text-primary underline-offset-4 hover:underline" to="/">
        <ArrowLeft className="size-4" aria-hidden="true" /> Return to the dashboard
      </Link>
    </PageContent>
  );
}
