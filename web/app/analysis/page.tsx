import type { Metadata } from "next";
import Link from "next/link";
import { AnalysisDashboard } from "@/components/analysis/analysis-dashboard";
import { Container } from "@/components/layout/container";
import { PageHeader } from "@/components/layout/page-header";

export const metadata: Metadata = { title: "Analysis" };

export default function AnalysisPage() {
  return (
    <Container className="pb-16">
      <PageHeader
        title="Overlap analysis"
        lede="How your funds overlap, and what you own across all of them. It describes your portfolio; it does not recommend changes."
      >
        <p className="text-sm">
          <Link href="/portfolio" className="text-link hover:underline">
            Edit your funds
          </Link>
          <span className="text-muted-foreground"> · </span>
          <Link href="/methodology" className="text-link hover:underline">
            How these numbers are worked out
          </Link>
        </p>
      </PageHeader>
      <AnalysisDashboard />
    </Container>
  );
}
