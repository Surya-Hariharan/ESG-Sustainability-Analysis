import { Link } from 'react-router-dom';
import PageContent from '@/components/PageContent';

export default function NotFoundPage() {
  return (
    <PageContent title="Page not found">
      <Link className="text-primary underline underline-offset-4" to="/">Return to the dashboard</Link>
    </PageContent>
  );
}
