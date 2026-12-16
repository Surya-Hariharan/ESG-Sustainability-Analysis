import { Link } from 'react-router-dom';
import { ArrowUpRight, Factory, Gavel, LineChart } from 'lucide-react';
import DotGrid from '@/components/DotGrid';

const research = [
  {
    icon: LineChart,
    title: 'Company ESG ratings',
    body: 'A historical company snapshot records environmental, social, and governance risk scores. Lower total scores indicate lower reported risk. Some companies have no recorded rating or component scores.',
  },
  {
    icon: Factory,
    title: 'U.S. utility emissions',
    body: 'The EPA pilot attributes reported facility emissions to companies using ownership shares. Coverage follows the facilities in the EPA reporting program.',
    source: 'https://www.epa.gov/ghgreporting/data-sets',
    sourceLabel: 'EPA emissions data',
  },
  {
    icon: Gavel,
    title: 'Enforcement research',
    body: 'The project checked whether dated federal settlement records could support an independent risk model. The next model is still in development.',
    source: 'https://echo.epa.gov/tools/data-downloads',
    sourceLabel: 'EPA enforcement data',
  },
];

export default function HomePage() {
  return (
    <>
      <div className="relative isolate overflow-hidden"><div className="ambient" aria-hidden="true" />
      <section className="mx-auto grid max-w-screen-xl items-center gap-10 px-4 pb-14 pt-12 sm:px-8 sm:pb-20 sm:pt-20 lg:grid-cols-[1.1fr_0.9fr] lg:gap-14 lg:px-12 lg:pb-24 lg:pt-24" aria-labelledby="landing-title">
        <div>
          <p className="eyebrow fade-up mb-6">Historical ratings · EPA records</p>
          <h1 id="landing-title" className="fade-up delay-1 max-w-[12ch] text-[clamp(3.1rem,7.5vw,7.2rem)] font-semibold leading-[0.92] tracking-[-0.07em]">
            Understand <span className="gradient-text">ESG risk.</span>
          </h1>
          <p className="fade-up delay-2 mt-6 max-w-lg text-base text-muted-foreground sm:text-lg">
            See where company risk ratings come from, what EPA records can tell us, and what a new risk model needs to prove.
          </p>
          <div className="fade-up delay-3 mt-8 flex flex-wrap items-center gap-x-6 gap-y-4">
            <Link to="/predictor" className="inline-flex items-center gap-3 rounded-full bg-primary px-6 py-3.5 text-sm font-semibold text-primary-foreground shadow-[0_12px_28px_-10px_hsl(var(--primary)/0.8)] transition hover:-translate-y-0.5 hover:bg-primary/90">
              Explore risk assessment <ArrowUpRight className="size-4" aria-hidden="true" />
            </Link>
            <Link to="/#about" className="text-sm font-medium underline decoration-border underline-offset-[5px] hover:text-primary">About the project</Link>
          </div>
        </div>

        <figure className="coverage-panel fade-up delay-2 relative isolate overflow-hidden rounded-2xl border border-border p-6 sm:p-8">
          <figcaption className="relative z-10">
            <div className="flex min-h-52 flex-col justify-end sm:min-h-64">
              <p className="mb-5 text-sm font-medium">U.S. utilities covered by the emissions pilot</p>
              <p className="text-8xl font-semibold leading-none tracking-[-0.095em] sm:text-9xl">25</p>
            </div>
            <div className="mt-7 grid grid-cols-3 border-t pt-4 text-sm font-medium" aria-label="Reporting years">
              <span>2021</span><span>2022</span><span>2023</span>
            </div>
          </figcaption>
          <DotGrid
            className="coverage-grid"
            dotSize={2.8}
            gap={10}
            proximity={115}
            strength={0.65}
            tension={0.25}
            bounce={0.4}
            swell={0.65}
            stretch={0.25}
            glow={0.2}
            shockRadius={180}
            shockStrength={1.8}
            opacity={0.8}
            intro={false}
            dpr={1.5}
          />
        </figure>
      </section>
      </div>

      <section id="about" className="scroll-mt-20 border-t border-border/70 bg-card/50" aria-labelledby="about-title">
        <div className="mx-auto max-w-screen-xl px-4 py-16 sm:px-8 sm:py-20 lg:px-12">
          <h2 id="about-title" className="text-3xl font-semibold sm:text-4xl">About the project</h2>
          <p className="mt-4 max-w-2xl text-base text-muted-foreground">
            ESG stands for environmental, social, and governance. This project brings historical ratings and public records together so you can understand what each source measures and where coverage ends.
          </p>
          <div className="mt-12 grid gap-6 md:grid-cols-3">
            {research.map(({ icon: Icon, title, body, source, sourceLabel }) => (
              <article key={title} className="surface surface-hover p-6">
                <span className="mb-5 grid size-11 place-items-center rounded-lg bg-primary/10 text-primary"><Icon className="size-5" strokeWidth={2} aria-hidden="true" /></span>
                <h3 className="text-xl font-semibold">{title}</h3>
                <p className="mt-3 text-sm text-muted-foreground">{body}</p>
                {source && <a className="mt-5 inline-flex items-center gap-1.5 text-sm font-medium text-primary hover:underline underline-offset-4" href={source}>{sourceLabel} <ArrowUpRight className="size-4" aria-hidden="true" /></a>}
              </article>
            ))}
          </div>
        </div>
      </section>
    </>
  );
}
