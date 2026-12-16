import type { ReactNode } from 'react';

interface PageContentProps {
  title: string;
  description?: string;
  children: ReactNode;
}

export default function PageContent({ title, description, children }: PageContentProps) {
  return (
    <div className="mx-auto max-w-6xl space-y-7 px-4 py-8 sm:px-6 sm:py-12">
      <header className="space-y-2">
        <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl">{title}</h1>
        {description && <p className="max-w-3xl text-muted-foreground">{description}</p>}
      </header>
      {children}
    </div>
  );
}
