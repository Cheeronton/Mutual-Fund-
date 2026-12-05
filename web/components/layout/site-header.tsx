import Link from "next/link";
import { Search } from "lucide-react";
import { site, primaryNav } from "@/lib/site";
import { Container } from "./container";
import { ThemeToggle } from "./theme-toggle";

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-40 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/80">
      <Container className="flex h-14 items-center gap-4">
        <Link
          href="/"
          className="shrink-0 text-base font-semibold tracking-tight text-foreground"
          aria-label={`${site.name}, home`}
        >
          {site.name}
        </Link>

        <nav aria-label="Main" className="hidden md:block">
          <ul className="flex items-center gap-1 text-sm">
            {primaryNav.map((item) => (
              <li key={item.href}>
                <Link
                  href={item.href}
                  className="transition-ui rounded-md px-2.5 py-1.5 text-muted-foreground hover:bg-muted hover:text-foreground"
                >
                  {item.label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>

        {/* Global fund search. Works without JavaScript by sending ?q= to the home page; autocomplete arrives in M1. */}
        <form role="search" action="/" className="ml-auto flex min-w-0 flex-1 justify-end md:max-w-xs">
          <label htmlFor="global-search" className="sr-only">
            Search funds
          </label>
          <div className="relative w-full">
            <Search
              className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground"
              aria-hidden
            />
            <input
              id="global-search"
              name="q"
              type="search"
              placeholder="Search funds"
              autoComplete="off"
              className="transition-ui h-9 w-full rounded-lg border border-input bg-card pr-3 pl-8 text-sm placeholder:text-muted-foreground focus-visible:border-ring"
            />
          </div>
        </form>

        <ThemeToggle />
      </Container>
    </header>
  );
}
