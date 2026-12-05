import Link from "next/link";
import { dataSources, disclaimer, footerNav, primaryNav, site } from "@/lib/site";
import { Container } from "./container";

export function SiteFooter() {
  return (
    <footer className="mt-16 border-t bg-card">
      <Container className="space-y-6 py-8 text-sm">
        {/* On small screens the main nav lives here instead of the top bar. */}
        <nav aria-label="Footer" className="flex flex-wrap gap-x-5 gap-y-2">
          {[...new Map([...primaryNav, ...footerNav].map((i) => [i.href, i])).values()].map((item) => (
            <Link key={item.href} href={item.href} className="text-link hover:underline">
              {item.label}
            </Link>
          ))}
        </nav>

        <p className="max-w-3xl text-muted-foreground" data-testid="disclaimer">
          <strong className="font-semibold text-foreground">Disclaimer.</strong> {disclaimer}
        </p>

        <p className="text-muted-foreground">
          Sources:{" "}
          {dataSources.map((s, i) => (
            <span key={s.label}>
              {i > 0 && "; "}
              {s.use} from{" "}
              {s.href.startsWith("http") ? (
                <a href={s.href} className="text-link hover:underline" rel="noopener" target="_blank">
                  {s.label}
                </a>
              ) : (
                <Link href={s.href} className="text-link hover:underline">
                  {s.label}
                </Link>
              )}
            </span>
          ))}
          .
        </p>

        <p className="text-xs text-muted-foreground">{site.name} (working name).</p>
      </Container>
    </footer>
  );
}
