import type { Metadata } from "next";
import { Container } from "@/components/layout/container";
import { EmptyState, PageHeader } from "@/components/layout/page-header";

export const metadata: Metadata = { title: "Coverage" };

export default function CoveragePage() {
  return (
    <Container>
      <PageHeader
        title="Coverage"
        lede="Which fund houses and schemes have holdings data here, and how recent it is."
      />
      <EmptyState>No holdings data has been loaded yet.</EmptyState>
    </Container>
  );
}
