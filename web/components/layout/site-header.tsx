import Link from "next/link";
import { site, primaryNav } from "@/lib/site";
import { Container } from "./container";
import { HeaderSearch } from "./header-search";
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

        <div className="ml-auto flex min-w-0 flex-1 justify-end md:max-w-xs">
          <HeaderSearch />
        </div>

        <ThemeToggle />
      </Container>
    </header>
  );
}
