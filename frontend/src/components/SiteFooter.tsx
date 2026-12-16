import { Link } from 'react-router-dom';

export default function SiteFooter() {
  return (
    <footer className="border-t border-border/70 bg-card/40">
      <div className="mx-auto flex max-w-screen-xl flex-wrap items-center justify-between gap-4 px-4 py-8 text-sm text-muted-foreground sm:px-8 lg:px-12">
        <div>
          <Link to="/" className="font-semibold tracking-tight text-foreground">ESG Analytics</Link>
          <p className="mt-1 max-w-sm text-xs">Historical ratings and public EPA records, with clear limits on what each source can show.</p>
        </div>
        <nav aria-label="Footer" className="flex gap-6">
          <Link to="/predictor" className="transition-colors hover:text-foreground">Risk assessment</Link>
          <Link to="/#about" className="transition-colors hover:text-foreground">Data and methodology</Link>
        </nav>
      </div>
    </footer>
  );
}
