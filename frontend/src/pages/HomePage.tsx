import { Link } from 'react-router-dom';
import PageContent from '@/components/PageContent';

const sections = [
  { to: '/companies', title: 'Find a company', summary: 'Search the snapshot by name or ticker and review its recorded risk scores.' },
  { to: '/sectors', title: 'Compare peers', summary: 'Compare sector averages or trace reported utility emissions to EPA facility records.' },
  { to: '/controversies', title: 'Review controversies', summary: 'Filter companies by the controversy score recorded in the loaded dataset.' },
];

export default function HomePage() {
  return (
    <PageContent title="Explore company ESG risk" description="Find a company, compare it with peers, and inspect the evidence behind the numbers.">
      <div className="grid gap-4 sm:grid-cols-3">
        {sections.map(({ to, title, summary }) => (
          <Link key={to} to={to} className="rounded-lg border border-border bg-card p-5 hover:border-primary">
            <h2 className="mb-2 text-lg font-semibold">{title}</h2>
            <p className="text-sm text-muted-foreground">{summary}</p>
          </Link>
        ))}
      </div>
    </PageContent>
  );
}
