import type { Metadata } from "next";
import { Suspense } from "react";
import { Container } from "@/components/layout/container";
import { PageHeader } from "@/components/layout/page-header";
import { PortfolioBuilder } from "@/components/portfolio/portfolio-builder";
import { Skeleton } from "@/components/ui/skeleton";

export const metadata: Metadata = { title: "Portfolio" };

export default function PortfolioPage() {
  return (
    <Container>
      <PageHeader
        title="Your portfolio"
        lede="List your funds with the amount in each, in ₹ or units. Your list is saved only in this browser."
      />
      <Suspense fallback={<Skeleton className="h-40 w-full" />}>
        <PortfolioBuilder />
      </Suspense>

      <section id="cas" aria-labelledby="cas-title" className="mt-12 scroll-mt-20">
        <h2 id="cas-title" className="text-xl">
          Upload a CAS statement
        </h2>
        <p className="mt-2 text-sm text-muted-foreground">
          Coming soon: upload a CAMS, KFintech, NSDL or CDSL statement to fill this list automatically.
        </p>
      </section>
      <section id="csv" aria-labelledby="csv-title" className="mt-10 scroll-mt-20">
        <h2 id="csv-title" className="text-xl">
          Import a CSV
        </h2>
        <p className="mt-2 text-sm text-muted-foreground">Coming soon.</p>
      </section>
    </Container>
  );
}
