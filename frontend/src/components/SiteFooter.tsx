import { Link } from 'react-router-dom';
import { links } from './SiteNavigation';

export default function SiteFooter() {
  return (
    <footer className="border-t border-border/70 bg-card/40">
      <div className="mx-auto flex max-w-screen-xl flex-wrap items-center justify-between gap-4 px-4 py-8 text-sm text-muted-foreground sm:px-8 lg:px-12">
        <div>
          <Link to="/" className="font-semibold tracking-tight text-foreground">ESG Analytics</Link>
          <p className="mt-1 max-w-sm text-xs">Cold-start ESG risk estimation from public company profiles, evaluated against sector-average baselines.</p>
        </div>
        <nav aria-label="Footer" className="flex flex-wrap gap-6">
          {links.map(([to, label]) => <Link key={to} to={to} className="transition-colors hover:text-foreground">{label}</Link>)}
        </nav>
      </div>
    </footer>
  );
}
