import type { Metadata } from "next";
import { Container } from "@/components/layout/container";
import { EmptyState, PageHeader } from "@/components/layout/page-header";

export const metadata: Metadata = { title: "Portfolio" };

export default function PortfolioPage() {
  return (
    <Container>
      <PageHeader
        title="Your portfolio"
        lede="List your funds with the amount in each, in ₹ or units. Nothing leaves your browser unless you choose to share a link."
      />
      <EmptyState>No funds added yet.</EmptyState>
      <section id="cas" aria-labelledby="cas-title" className="mt-10 scroll-mt-20">
        <h2 id="cas-title" className="text-xl">
          Upload a CAS statement
        </h2>
        <p className="mt-2 text-sm text-muted-foreground">Coming soon.</p>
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
