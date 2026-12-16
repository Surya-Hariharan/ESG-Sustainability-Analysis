import { lazy, Suspense } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import AppShell from './components/AppShell';
import ResearchAssistant from './components/ResearchAssistant';

const HomePage = lazy(() => import('./pages/HomePage'));
const CompaniesPage = lazy(() => import('./pages/CompaniesPage'));
const SectorsPage = lazy(() => import('./pages/SectorsPage'));
const ControversiesPage = lazy(() => import('./pages/ControversiesPage'));
const RiskAssessmentPage = lazy(() => import('./pages/RiskAssessmentPage'));
const AboutPage = lazy(() => import('./pages/AboutPage'));
const NotFoundPage = lazy(() => import('./pages/NotFoundPage'));

const queryClient = new QueryClient({
  defaultOptions: { queries: { refetchOnWindowFocus: false, retry: false, staleTime: 60_000 } },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppShell>
          <Suspense fallback={<p className="mx-auto max-w-6xl px-6 py-12" role="status">Loading page…</p>}>
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/companies" element={<CompaniesPage />} />
              <Route path="/sectors" element={<SectorsPage />} />
              <Route path="/controversies" element={<ControversiesPage />} />
              <Route path="/predictor" element={<RiskAssessmentPage />} />
              <Route path="/about" element={<AboutPage />} />
              <Route path="*" element={<NotFoundPage />} />
            </Routes>
          </Suspense>
        </AppShell>
        <ResearchAssistant />
      </BrowserRouter>
    </QueryClientProvider>
  );
}
