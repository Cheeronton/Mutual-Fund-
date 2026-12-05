import { Suspense } from "react";
import { notFound } from "next/navigation";
import { Container } from "@/components/layout/container";
import { EmptyState, PageHeader } from "@/components/layout/page-header";
import { Skeleton } from "@/components/ui/skeleton";
import { isValidIsin } from "@/lib/routes";

async function StockBody({ params }: { params: PageProps<"/stocks/[isin]">["params"] }) {
  const { isin } = await params;
  if (!isValidIsin(isin)) notFound();
  return (
    <>
      <PageHeader
        title={<span className="font-mono">{isin}</span>}
        lede="Which funds hold this stock, and at what weight."
      />
      <EmptyState>No holdings data for this stock yet.</EmptyState>
    </>
  );
}

export default function StockPage(props: PageProps<"/stocks/[isin]">) {
  return (
    <Container>
      <Suspense fallback={<Skeleton className="mt-10 h-24 w-full" />}>
        <StockBody params={props.params} />
      </Suspense>
    </Container>
  );
}
