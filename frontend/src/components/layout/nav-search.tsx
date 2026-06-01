"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useId, useRef, useState } from "react";
import { Search } from "lucide-react";
import { cn } from "@/lib/utils";

type SearchHit = {
  slug: string;
  full_name: string;
  person_type: string;
  title: string | null;
};

async function fetchIndividuals(query: string): Promise<SearchHit[]> {
  const q = encodeURIComponent(query.trim());
  if (!q) return [];
  const res = await fetch(`/api/proxy/individuals?search=${q}&limit=8`);
  if (!res.ok) return [];
  return res.json();
}

export function NavSearch({ className }: { className?: string }) {
  const router = useRouter();
  const listId = useId();
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<SearchHit[]>([]);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const wrapRef = useRef<HTMLDivElement>(null);

  const goTrades = useCallback(
    (q: string) => {
      const trimmed = q.trim();
      if (!trimmed) return;
      router.push(`/trades?search=${encodeURIComponent(trimmed)}`);
      setOpen(false);
      setQuery("");
      setHits([]);
    },
    [router]
  );

  const goProfile = useCallback(
    (slug: string) => {
      router.push(`/people/${slug}`);
      setOpen(false);
      setQuery("");
      setHits([]);
    },
    [router]
  );

  useEffect(() => {
    if (!query.trim()) {
      setHits([]);
      setLoading(false);
      return;
    }
    setLoading(true);
    const t = window.setTimeout(async () => {
      const results = await fetchIndividuals(query);
      setHits(results);
      setLoading(false);
      setOpen(true);
      setActiveIndex(-1);
    }, 280);
    return () => window.clearTimeout(t);
  }, [query]);

  useEffect(() => {
    function onDocClick(e: MouseEvent) {
      if (!wrapRef.current?.contains(e.target as Node)) setOpen(false);
    }
    document.addEventListener("mousedown", onDocClick);
    return () => document.removeEventListener("mousedown", onDocClick);
  }, []);

  const onKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Escape") {
      setOpen(false);
      return;
    }
    if (e.key === "Enter") {
      e.preventDefault();
      if (activeIndex >= 0 && hits[activeIndex]) {
        goProfile(hits[activeIndex].slug);
      } else {
        goTrades(query);
      }
      return;
    }
    if (!open || !hits.length) return;
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActiveIndex((i) => (i + 1) % hits.length);
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActiveIndex((i) => (i <= 0 ? hits.length - 1 : i - 1));
    }
  };

  const showPanel = open && query.trim().length > 0;

  return (
    <div ref={wrapRef} className={cn("relative w-full max-w-xs lg:max-w-sm", className)}>
      <label htmlFor={listId} className="sr-only">
        Search people and tickers
      </label>
      <div className="relative">
        <Search
          size={14}
          className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-terminal-muted"
          aria-hidden
        />
        <input
          id={listId}
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onFocus={() => query.trim() && setOpen(true)}
          onKeyDown={onKeyDown}
          placeholder="Search name or ticker…"
          autoComplete="off"
          role="combobox"
          aria-expanded={showPanel}
          aria-controls={`${listId}-listbox`}
          aria-autocomplete="list"
          className={cn(
            "w-full rounded-dt border border-terminal-border bg-terminal-bg py-1.5 pl-8 pr-3",
            "text-xs text-terminal-text placeholder:text-terminal-muted",
            "transition-all duration-300 focus:border-terminal-accent focus:ring-1 focus:ring-terminal-accent/30 focus:shadow-neon-accent"
          )}
        />
      </div>

      {showPanel && (
        <ul
          id={`${listId}-listbox`}
          role="listbox"
          className="absolute left-0 right-0 top-[calc(100%+4px)] z-[60] max-h-64 overflow-auto rounded-dt-lg border border-terminal-border bg-terminal-panel py-1 shadow-panel"
        >
          {loading && (
            <li className="px-3 py-2 text-2xs text-terminal-muted">Searching…</li>
          )}
          {!loading && hits.length === 0 && (
            <li className="px-3 py-2 text-2xs text-terminal-muted">No people found</li>
          )}
          {hits.map((hit, i) => (
            <li key={hit.slug} role="option" aria-selected={i === activeIndex}>
              <button
                type="button"
                className={cn(
                  "flex w-full flex-col items-start px-3 py-2 text-left text-xs transition-colors",
                  i === activeIndex
                    ? "bg-terminal-accent-muted text-terminal-text"
                    : "text-terminal-text hover:bg-terminal-accent-muted/50"
                )}
                onMouseEnter={() => setActiveIndex(i)}
                onClick={() => goProfile(hit.slug)}
              >
                <span className="font-medium">{hit.full_name}</span>
                <span className="text-2xs text-terminal-muted">
                  {hit.person_type}
                  {hit.title ? ` · ${hit.title}` : ""}
                </span>
              </button>
            </li>
          ))}
          <li className="border-t border-terminal-border">
            <button
              type="button"
              className="w-full px-3 py-2 text-left text-2xs text-terminal-accent hover:bg-terminal-accent-muted/30"
              onClick={() => goTrades(query)}
            >
              Search trades for &ldquo;{query.trim()}&rdquo;
            </button>
          </li>
        </ul>
      )}
    </div>
  );
}
