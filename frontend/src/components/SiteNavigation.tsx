import { useState } from 'react';
import { NavLink } from 'react-router-dom';
import { BarChart3, Moon, Sun } from 'lucide-react';
import { cn } from '@/lib/utils';

const linkClass = ({ isActive }: { isActive: boolean }) => cn(
  'whitespace-nowrap rounded-lg px-3 py-2 text-sm font-medium sm:px-4',
  'transition-colors',
  isActive ? 'bg-primary/10 text-primary' : 'text-muted-foreground hover:bg-muted hover:text-foreground',
);

export const links = [['/', 'Insights'], ['/companies', 'Companies'], ['/model', 'Model'], ['/predictor', 'Estimator']] as const;

export default function SiteNavigation() {
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light');
  const isDark = theme === 'dark';

  function toggleTheme() {
    const next = isDark ? 'light' : 'dark';
    document.documentElement.dataset.theme = next;
    setTheme(next);
    try {
      localStorage.setItem('esg-theme', next);
    } catch {
      // The current page still changes theme when storage is unavailable.
    }
  }

  return (
    <header className="sticky top-0 z-40 border-b border-border/60 bg-background/75 backdrop-blur-xl backdrop-saturate-150">
      <div className="mx-auto flex min-h-[4.5rem] max-w-screen-xl items-center justify-between gap-2 px-4 sm:px-8 lg:px-12">
        <NavLink end to="/" className="flex shrink-0 items-center gap-3 font-semibold tracking-tight">
          <span aria-hidden="true" className="grid size-9 place-items-center rounded-lg bg-primary text-primary-foreground shadow-card">
            <BarChart3 className="size-[18px]" strokeWidth={2.25} />
          </span>
          <span className="text-base">ESG<span className="hidden sm:inline"> Analytics</span><span className="sr-only sm:hidden"> Analytics</span></span>
        </NavLink>
        <div className="flex items-center gap-2 sm:gap-5">
          <nav aria-label="Main navigation" className="flex items-center gap-0.5">
            {links.map(([to, label]) => <NavLink key={to} end to={to} className={linkClass}>{label}</NavLink>)}
          </nav>
          <button
            type="button"
            aria-label="Dark mode"
            role="switch"
            aria-checked={isDark}
            title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
            onClick={toggleTheme}
            className="grid size-10 shrink-0 place-items-center rounded-lg border border-border bg-card/60 text-foreground transition-colors hover:bg-muted"
          >
            {isDark ? <Sun className="size-[18px]" aria-hidden="true" /> : <Moon className="size-[18px]" aria-hidden="true" />}
          </button>
        </div>
      </div>
    </header>
  );
}
