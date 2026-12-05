import type { ReactNode } from "react";

export function PageHeader({
  title,
  lede,
  children,
}: {
  title: ReactNode;
  lede?: ReactNode;
  children?: ReactNode;
}) {
  return (
    <div className="space-y-2 pt-10 pb-6">
      <h1 className="text-3xl text-foreground">{title}</h1>
      {lede && <p className="max-w-2xl text-base text-muted-foreground">{lede}</p>}
      {children}
    </div>
  );
}

/** One-line empty state inside a bordered card. */
export function EmptyState({ children }: { children: ReactNode }) {
  return <div className="rounded-xl border bg-card px-5 py-8 text-sm text-muted-foreground">{children}</div>;
}

/** Marks synthetic fixture data so it is never mistaken for real figures. */
export function SampleBadge() {
  return (
    <span
      className="inline-flex items-center rounded-md bg-sample px-1.5 py-0.5 text-xs font-semibold tracking-wide text-sample-foreground"
      title="Synthetic sample data, not a real fund"
    >
      SAMPLE
    </span>
  );
}
