import type { Metadata } from "next";
import { Container } from "@/components/layout/container";
import { PageHeader } from "@/components/layout/page-header";

export const metadata: Metadata = { title: "Methodology" };

export default function MethodologyPage() {
  return (
    <Container>
      <PageHeader
        title="Methodology"
        lede="How each number on this site is calculated, with a worked example."
      />
      <div className="max-w-2xl space-y-4 text-base">
        <p>
          <strong>Pairwise overlap.</strong> For every stock that two funds both hold, take the smaller of its
          two weights (as % of net assets) and add these up.
        </p>
        <p className="text-sm text-muted-foreground">The full methodology arrives with the overlap engine.</p>
      </div>
    </Container>
  );
}
