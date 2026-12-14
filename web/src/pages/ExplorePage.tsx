import { Search, SearchX } from "lucide-react";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { listBirds } from "../api/birds";
import { BirdCard } from "../components/bird/BirdCard";
import { DemoNotice } from "../components/DemoNotice";
import { EmptyState, ErrorState, LoadingState, PageHeader } from "../components/States";
import { config } from "../config";
import { useAsync } from "../hooks/useAsync";

export function ExplorePage() {
  // Keep the query in the URL (?q=...) so searches can be shared and survive reloads.
  const [params, setParams] = useSearchParams();
  const urlQuery = params.get("q") ?? "";
  const [input, setInput] = useState(urlQuery);

  // Debounce: wait 300 ms after the last keystroke before searching.
  useEffect(() => {
    const t = setTimeout(() => {
      const q = input.trim();
      if (q !== urlQuery) setParams(q ? { q } : {}, { replace: true });
    }, 300);
    return () => clearTimeout(t);
  }, [input, urlQuery, setParams]);

  const { data, error, loading, retry } = useAsync((signal) => listBirds(urlQuery, { signal }), [urlQuery]);

  return (
    <div className="mx-auto max-w-6xl px-5 pt-12 sm:px-8">
      <PageHeader title="Explore birds">
        Search by common name, scientific name, family or local name.
      </PageHeader>

      {config.demoMode && (
        <div className="mb-6">
          <DemoNotice>Showing six sample species. The full catalogue will come from the bird database.</DemoNotice>
        </div>
      )}

      <form role="search" onSubmit={(e) => e.preventDefault()} className="relative mb-10 max-w-xl">
        <label htmlFor="bird-search" className="sr-only">Search birds</label>
        <Search className="pointer-events-none absolute left-5 top-1/2 size-5 -translate-y-1/2 text-forest/60" aria-hidden />
        <input
          id="bird-search"
          type="search"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Try “myna”, “Passeridae” or “Mor”"
          className="w-full rounded-full border border-sand-deep bg-white py-3.5 pl-13 pr-5 text-base text-forest-deep placeholder:text-forest-deep/45 focus:border-sky-deep focus:outline-none focus:ring-4 focus:ring-sky"
        />
      </form>

      {loading && !data ? (
        <LoadingState label="Loading birds" />
      ) : error ? (
        <ErrorState title="Couldn't load birds" message={error} onRetry={retry} />
      ) : data && data.items.length === 0 ? (
        <EmptyState icon={<SearchX className="size-6" />} title={`No birds match “${urlQuery}”`}>
          Check the spelling, or search by family or scientific name instead.
        </EmptyState>
      ) : (
        data && (
          <>
            <p className="mb-4 text-sm text-forest-deep/60" aria-live="polite">
              {data.total} species
              {urlQuery && ` matching “${urlQuery}”`}
            </p>
            <ul className={`grid gap-6 sm:grid-cols-2 lg:grid-cols-3 transition-opacity ${loading ? "opacity-60" : ""}`}>
              {data.items.map((b) => (
                <li key={b.id}>
                  <BirdCard bird={b} />
                </li>
              ))}
            </ul>
          </>
        )
      )}
    </div>
  );
}
