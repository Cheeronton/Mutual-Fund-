import type { Metadata } from "next";
import { Container } from "@/components/layout/container";
import { PageHeader } from "@/components/layout/page-header";
import { disclaimer } from "@/lib/site";

export const metadata: Metadata = { title: "Disclaimer" };

export default function DisclaimerPage() {
  return (
    <Container>
      <PageHeader title="Disclaimer" />
      <div className="max-w-2xl space-y-4 text-base">
        <p>{disclaimer}</p>
        <p>
          This site describes what funds hold. It does not recommend buying, selling or switching any fund,
          and it does not rate or rank funds.
        </p>
      </div>
    </Container>
  );
}
