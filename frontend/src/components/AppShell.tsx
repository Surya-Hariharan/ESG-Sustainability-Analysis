import { useEffect, type ReactNode } from 'react';
import { useLocation } from 'react-router-dom';
import SiteNavigation from './SiteNavigation';
import SiteFooter from './SiteFooter';

export default function AppShell({ children }: { children: ReactNode }) {
  const { pathname, hash } = useLocation();

  useEffect(() => {
    if (hash === '#about') {
      document.getElementById('about')?.scrollIntoView();
    } else if (!hash) {
      window.scrollTo(0, 0);
    }
  }, [pathname, hash]);

  return (
    <div className="flex min-h-screen flex-col bg-background text-foreground">
      <a href="#main-content" className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:bg-background focus:p-3">
        Skip to main content
      </a>
      <SiteNavigation />
      <main id="main-content" className="flex-1">{children}</main>
      <SiteFooter />
    </div>
  );
}
