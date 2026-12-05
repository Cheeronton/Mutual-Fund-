import type { Metadata } from "next";
import { Container } from "@/components/layout/container";
import { PageHeader } from "@/components/layout/page-header";

export const metadata: Metadata = { title: "Privacy" };

export default function PrivacyPage() {
  return (
    <Container>
      <PageHeader
        title="Privacy"
        lede="What this site processes, and what it keeps. Short version: nothing about you."
      />
      <div className="max-w-2xl space-y-4 text-base">
        <p>There are no accounts, no advertising and no third-party trackers.</p>
        <p>
          The funds and amounts you enter are saved only in your own browser (local storage). Share links
          contain scheme codes and percentage allocations only, never ₹ amounts or personal details.
        </p>
        <p className="text-sm text-muted-foreground">
          This page will describe CAS statement processing in full before that feature goes live.
        </p>
      </div>
    </Container>
  );
}
