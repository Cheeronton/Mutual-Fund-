import { Suspense } from "react";
import { notFound } from "next/navigation";
import { Container } from "@/components/layout/container";
import { EmptyState, PageHeader } from "@/components/layout/page-header";
import { Skeleton } from "@/components/ui/skeleton";
import { parseComparePair } from "@/lib/routes";

async function CompareBody({ params }: { params: PageProps<"/compare/[pair]">["params"] }) {
  const { pair } = await params;
  const slugs = parseComparePair(pair);
  if (!slugs) notFound();
  return (
    <>
      <PageHeader
        title={
          <>
            <span className="font-mono text-xl">{slugs[0]}</span> vs{" "}
            <span className="font-mono text-xl">{slugs[1]}</span>
          </>
        }
        lede="How much these two funds overlap, and in which stocks."
      />
      <EmptyState>Comparison data is not available yet.</EmptyState>
    </>
  );
}

export default function ComparePage(props: PageProps<"/compare/[pair]">) {
  return (
    <Container>
      <Suspense fallback={<Skeleton className="mt-10 h-24 w-full" />}>
        <CompareBody params={props.params} />
      </Suspense>
    </Container>
  );
}
