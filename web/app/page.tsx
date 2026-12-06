import Link from "next/link";
import { Container, Grid } from "@/components/layout/container";
import { EmptyState } from "@/components/layout/page-header";
import { FundPicker } from "@/components/funds/fund-picker";
import { site } from "@/lib/site";

const steps = [
  {
    n: 1,
    title: "Pick your funds",
    body: "Search by name and add up to 10 schemes, or upload a CAS statement.",
  },
  {
    n: 2,
    title: "Add amounts",
    body: "Enter ₹ or units for each fund. Leave them out and we assume equal amounts.",
  },
  {
    n: 3,
    title: "See the overlap",
    body: "Pairwise overlap, the stocks you really own, and sector and size mix.",
  },
];

export default function HomePage() {
  return (
    <Container>
      <section aria-labelledby="hero-title" className="py-14 sm:py-20">
        <h1 id="hero-title" className="max-w-3xl text-3xl text-foreground sm:text-5xl">
          {site.tagline}
        </h1>
        <p className="mt-4 max-w-2xl text-base text-muted-foreground">
          Many funds hold the same stocks. Add yours to see how much they overlap, by portfolio weight, using
          each fund&apos;s latest monthly disclosure.
        </p>

        <div className="mt-8">
          <FundPicker />
        </div>
      </section>

      <section aria-labelledby="how-title" className="border-t py-12">
        <h2 id="how-title" className="text-xl">
          How it works
        </h2>
        <Grid className="mt-6">
          {steps.map((s) => (
            <div key={s.n} className="col-span-12 rounded-xl border bg-card p-5 md:col-span-4">
              <p className="num text-sm font-semibold text-link">Step {s.n}</p>
              <h3 className="mt-1 text-base">{s.title}</h3>
              <p className="mt-1 text-sm text-muted-foreground">{s.body}</p>
            </div>
          ))}
        </Grid>
      </section>

      <Grid className="border-t py-12">
        <section aria-labelledby="popular-title" className="col-span-12 md:col-span-7">
          <h2 id="popular-title" className="text-xl">
            Popular comparisons
          </h2>
          <div className="mt-4">
            <EmptyState>Popular comparisons will appear here once people start using the tool.</EmptyState>
          </div>
        </section>
        <section aria-labelledby="method-title" className="col-span-12 md:col-span-5">
          <h2 id="method-title" className="text-xl">
            How we measure overlap
          </h2>
          <p className="mt-4 text-sm text-muted-foreground">
            For each stock two funds both hold, we take the smaller of the two weights and add them up. Two
            identical funds score 100%; two funds with nothing in common score 0%.
          </p>
          <Link href="/methodology" className="mt-3 inline-block text-sm text-link hover:underline">
            Read the methodology
          </Link>
        </section>
      </Grid>
    </Container>
  );
}
