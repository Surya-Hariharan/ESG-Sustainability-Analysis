import PageContent from '@/components/PageContent';

export default function AboutPage() {
  return (
    <PageContent title="Data and methodology">
      <div className="max-w-3xl space-y-6">
        <section className="space-y-2">
          <h2 className="text-xl font-semibold">Company snapshot</h2>
          <p className="text-muted-foreground">Rankings use reported total ESG risk, with lower scores listed first. Sector averages use companies with a recorded total score. The dashboard displays missing scores as unavailable.</p>
        </section>
        <section className="space-y-2">
          <h2 className="text-xl font-semibold">U.S. utility emissions</h2>
          <p className="text-muted-foreground">The pilot attributes covered facility emissions using EPA ownership shares and compares each company with the median of other reporting companies in the pilot. It covers reporting years 2021–2023.</p>
          <a className="text-primary underline underline-offset-4" href="https://www.epa.gov/ghgreporting/data-sets">EPA Greenhouse Gas Reporting Program</a>
        </section>
        <section className="space-y-2">
          <h2 className="text-xl font-semibold">Risk scoring demo</h2>
          <p className="text-muted-foreground">The interactive demo shows how a three-input average changes when you vary ESG performance scores. Experimental model availability is reported separately.</p>
        </section>
      </div>
    </PageContent>
  );
}
