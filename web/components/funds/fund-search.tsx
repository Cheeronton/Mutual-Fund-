"use client";

import { Loader2, Search } from "lucide-react";
import { useEffect, useId, useRef, useState } from "react";
import { SampleBadge } from "@/components/layout/page-header";
import { ApiError, type Scheme, searchFunds, type Source } from "@/lib/api";
import { cn } from "@/lib/utils";

const DEBOUNCE_MS = 200;

type Props = {
  onSelect: (scheme: Scheme, source: Source) => void;
  label: string;
  hideLabel?: boolean;
  placeholder?: string;
  size?: "lg" | "sm";
  autoFocus?: boolean;
  className?: string;
};

type State =
  | { kind: "idle" }
  | { kind: "loading" }
  | { kind: "results"; results: Scheme[]; source: Source }
  | { kind: "error"; message: string };

/**
 * Fund autocomplete (WAI-ARIA combobox with a listbox popup).
 * Arrow keys move, Enter picks, Escape closes.
 */
export function FundSearch({
  onSelect,
  label,
  hideLabel,
  placeholder = "Search by fund or AMC name",
  size = "lg",
  autoFocus,
  className,
}: Props) {
  const id = useId();
  const listId = `${id}-list`;
  const [query, setQuery] = useState("");
  const [fetched, setState] = useState<State>({ kind: "idle" });
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const q = query.trim();
    if (q.length < 2) return;
    const ctrl = new AbortController();
    const t = setTimeout(async () => {
      setState({ kind: "loading" });
      try {
        const r = await searchFunds(q, ctrl.signal);
        setState({ kind: "results", results: r.results, source: r.source });
        setActive(r.results.length ? 0 : -1);
      } catch (e) {
        if ((e as Error).name === "AbortError") return;
        setState({ kind: "error", message: e instanceof ApiError ? e.message : "Search failed." });
      }
    }, DEBOUNCE_MS);
    return () => {
      clearTimeout(t);
      ctrl.abort();
    };
  }, [query]);

  const state: State = query.trim().length < 2 ? { kind: "idle" } : fetched;
  const results = state.kind === "results" ? state.results : [];
  const showList = open && query.trim().length >= 2 && state.kind !== "idle";

  function choose(i: number) {
    if (state.kind !== "results" || !state.results[i]) return;
    onSelect(state.results[i], state.source);
    setQuery("");
    setOpen(false);
    setActive(-1);
    inputRef.current?.focus();
  }

  function onKeyDown(e: React.KeyboardEvent<HTMLInputElement>) {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setOpen(true);
      setActive((a) => (results.length ? (a + 1) % results.length : -1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActive((a) => (results.length ? (a - 1 + results.length) % results.length : -1));
    } else if (e.key === "Enter") {
      if (showList && active >= 0) {
        e.preventDefault();
        choose(active);
      }
    } else if (e.key === "Escape") {
      if (open) {
        e.preventDefault();
        setOpen(false);
      } else setQuery("");
    }
  }

  const status =
    state.kind === "results"
      ? `${state.results.length} fund${state.results.length === 1 ? "" : "s"} found`
      : state.kind === "error"
        ? state.message
        : "";

  return (
    <div className={cn("relative w-full", className)}>
      <label htmlFor={`${id}-input`} className={cn("mb-2 block text-sm font-medium", hideLabel && "sr-only")}>
        {label}
      </label>
      <div className="relative">
        <Search
          className={cn(
            "pointer-events-none absolute top-1/2 -translate-y-1/2 text-muted-foreground",
            size === "lg" ? "left-4 size-5" : "left-2.5 size-4",
          )}
          aria-hidden
        />
        <input
          ref={inputRef}
          id={`${id}-input`}
          type="text"
          role="combobox"
          aria-expanded={showList}
          aria-controls={listId}
          aria-autocomplete="list"
          aria-activedescendant={showList && active >= 0 ? `${id}-opt-${active}` : undefined}
          autoComplete="off"
          spellCheck={false}
          autoFocus={autoFocus}
          maxLength={100}
          value={query}
          placeholder={placeholder}
          onChange={(e) => {
            setQuery(e.target.value);
            setOpen(true);
          }}
          onFocus={() => setOpen(true)}
          onBlur={() => setTimeout(() => setOpen(false), 120)}
          onKeyDown={onKeyDown}
          className={cn(
            "transition-ui w-full rounded-xl border border-input bg-card placeholder:text-muted-foreground focus-visible:border-ring",
            size === "lg" ? "h-12 pr-10 pl-11 text-base" : "h-9 rounded-lg pr-8 pl-8 text-sm",
          )}
        />
        {state.kind === "loading" && (
          <Loader2
            className="absolute top-1/2 right-3 size-4 -translate-y-1/2 animate-spin text-muted-foreground"
            aria-hidden
          />
        )}
      </div>

      <p className="sr-only" role="status" aria-live="polite">
        {status}
      </p>

      {showList && (
        <div className="absolute z-50 mt-1 w-full min-w-72 overflow-hidden rounded-xl border bg-popover shadow-sm">
          {state.kind === "error" && <p className="px-4 py-3 text-sm text-destructive">{state.message}</p>}
          {state.kind === "loading" && <p className="px-4 py-3 text-sm text-muted-foreground">Searching…</p>}
          {state.kind === "results" && results.length === 0 && (
            <p className="px-4 py-3 text-sm text-muted-foreground">
              No equity or hybrid funds match &ldquo;{query.trim()}&rdquo;.
            </p>
          )}
          <ul id={listId} role="listbox" aria-label="Funds" className="max-h-96 overflow-y-auto">
            {results.map((s, i) => (
              <li
                key={s.slug}
                id={`${id}-opt-${i}`}
                role="option"
                aria-selected={i === active}
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => choose(i)}
                onMouseEnter={() => setActive(i)}
                className={cn(
                  "cursor-pointer border-b px-4 py-2.5 last:border-b-0",
                  i === active && "bg-accent text-accent-foreground",
                )}
              >
                <div className="flex items-start justify-between gap-3">
                  <span className="text-sm font-medium">{s.name}</span>
                  {s.default_plan && (
                    <span className="shrink-0 rounded-md border px-1.5 py-0.5 text-xs whitespace-nowrap text-muted-foreground">
                      {s.default_plan.label}
                    </span>
                  )}
                </div>
                <div className="mt-0.5 flex flex-wrap items-center gap-x-2 text-xs text-muted-foreground">
                  <span>{s.amc}</span>
                  {s.sub_category && <span aria-hidden>·</span>}
                  {s.sub_category && <span>{s.sub_category}</span>}
                  {state.kind === "results" && state.source.is_sample && <SampleBadge />}
                </div>
              </li>
            ))}
          </ul>
          {state.kind === "results" && results.length > 0 && (
            <p className="border-t px-4 py-1.5 text-xs text-muted-foreground">
              Fund list from {state.source.is_sample ? "SAMPLE fixtures" : "mfapi.in"}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
