import { Link } from 'react-router-dom';

export default function SiteFooter() {
  return (
    <footer className="border-t border-border">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-5 text-sm text-muted-foreground sm:px-6">
        <span>ESG Analytics</span>
        <Link to="/about" className="underline underline-offset-4">Data and methodology</Link>
      </div>
    </footer>
  );
}
