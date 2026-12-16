import { NavLink } from 'react-router-dom';
import { cn } from '@/lib/utils';

const navigation = [
  ['/companies', 'Companies'],
  ['/sectors', 'Sectors'],
  ['/controversies', 'Controversies'],
  ['/predictor', 'Risk assessment'],
  ['/about', 'About'],
];

export default function SiteNavigation() {
  return (
    <header className="border-b border-border">
      <nav aria-label="Main navigation" className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-4 sm:px-6">
        <NavLink end to="/" className="font-semibold text-primary">ESG Analytics</NavLink>
        <div className="flex flex-wrap items-center gap-x-1">
          {navigation.map(([path, label]) => (
            <NavLink
              key={path}
              to={path}
              className={({ isActive }) => cn(
                'rounded px-2.5 py-2 text-sm hover:bg-muted hover:text-foreground',
                isActive ? 'bg-muted font-medium text-foreground' : 'text-muted-foreground',
              )}
            >
              {label}
            </NavLink>
          ))}
        </div>
      </nav>
    </header>
  );
}
