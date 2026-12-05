import { Suspense } from "react";
import { notFound } from "next/navigation";
import { Container } from "@/components/layout/container";
import { EmptyState, PageHeader } from "@/components/layout/page-header";
import { Skeleton } from "@/components/ui/skeleton";
import { isValidSlug } from "@/lib/routes";

async function FundBody({ params }: { params: PageProps<"/funds/[slug]">["params"] }) {
  const { slug } = await params;
  if (!isValidSlug(slug)) notFound();
  return (
    <>
      <PageHeader
        title={<span className="font-mono text-xl">{slug}</span>}
        lede="Latest holdings, sector and size mix."
      />
      <EmptyState>Holdings for this fund are not available yet.</EmptyState>
    </>
  );
}

export default function FundPage(props: PageProps<"/funds/[slug]">) {
  return (
    <Container>
      <Suspense fallback={<Skeleton className="mt-10 h-24 w-full" />}>
        <FundBody params={props.params} />
      </Suspense>
    </Container>
  );
}
