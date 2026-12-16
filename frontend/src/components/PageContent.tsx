import type { ReactNode } from 'react';

interface PageContentProps {
  title: string;
  description?: string;
  children: ReactNode;
}

export default function PageContent({ title, description, children }: PageContentProps) {
  return (
    <div className="relative isolate">
    <div className="ambient" aria-hidden="true" />
    <div className="mx-auto max-w-screen-xl space-y-10 px-4 py-10 sm:px-8 sm:py-14 lg:px-12">
      <header className="fade-up space-y-3">
        <h1 className="text-3xl font-semibold sm:text-4xl">{title}</h1>
        {description && <p className="max-w-2xl text-base text-muted-foreground sm:text-lg">{description}</p>}
      </header>
      {children}
    </div>
    </div>
  );
}
