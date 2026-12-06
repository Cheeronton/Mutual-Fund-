import { Suspense } from "react";
import { notFound } from "next/navigation";
import { AddToPortfolio } from "@/components/funds/add-to-portfolio";
import { Container } from "@/components/layout/container";
import { EmptyState, PageHeader, SampleBadge } from "@/components/layout/page-header";
import { Skeleton } from "@/components/ui/skeleton";
import { ApiError, getFund, type Scheme } from "@/lib/api";
import { isValidSlug } from "@/lib/routes";

async function FundBody({ params }: { params: PageProps<"/funds/[slug]">["params"] }) {
  const { slug } = await params;
  if (!isValidSlug(slug)) notFound();
  let scheme: Scheme;
  try {
    scheme = await getFund(slug);
  } catch (e) {
    if (e instanceof ApiError && e.status === 404) notFound();
    return (
      <>
        <PageHeader title="Fund details unavailable" />
        <EmptyState>
          {e instanceof ApiError ? e.message : "Something went wrong loading this fund."}
        </EmptyState>
      </>
    );
  }
  const sample = scheme.amc.startsWith("Sample") || scheme.amc.startsWith("Demo");
  return (
    <>
      <PageHeader
        title={scheme.name}
        lede={
          <>
            {scheme.amc}
            {scheme.sub_category ? ` · ${scheme.sub_category}` : ""}
          </>
        }
      >
        {sample && <SampleBadge />}
      </PageHeader>
      <div className="space-y-8">
        <AddToPortfolio scheme={scheme} sample={sample} />
        <section aria-labelledby="plans-title" className="rounded-xl border bg-card">
          <h2 id="plans-title" className="border-b px-4 py-3 text-base">
            Plans and options
          </h2>
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-left text-xs text-muted-foreground">
                <th scope="col" className="px-4 py-2 font-medium">
                  Plan
                </th>
                <th scope="col" className="px-4 py-2 font-medium">
                  AMFI code
                </th>
              </tr>
            </thead>
            <tbody>
              {scheme.plans.map((p) => (
                <tr key={p.code} className="border-b last:border-b-0">
                  <td className="px-4 py-2">{p.label}</td>
                  <td className="px-4 py-2 font-mono">{p.code}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
        <p className="text-sm text-muted-foreground">
          All plans and options of a scheme hold the same portfolio. Holdings, sector and size split arrive in
          a later update.
        </p>
      </div>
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
