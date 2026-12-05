import type { Metadata } from "next";
import { Container } from "@/components/layout/container";
import { EmptyState, PageHeader } from "@/components/layout/page-header";

export const metadata: Metadata = { title: "Analysis" };

export default function AnalysisPage() {
  return (
    <Container>
      <PageHeader
        title="Overlap analysis"
        lede="How your funds overlap, and what you own across all of them."
      />
      <EmptyState>Add at least two funds on the Portfolio page to see an analysis.</EmptyState>
    </Container>
  );
}
