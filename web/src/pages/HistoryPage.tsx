import { Clock, ImageOff, Trash2 } from "lucide-react";
import { Link } from "react-router-dom";
import { EmptyState, PageHeader } from "../components/States";
import { useHistory, type HistoryEntry } from "../hooks/useLocalStore";

const dateFmt = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" });

function statusText(h: HistoryEntry) {
  if (h.status === "unrecognized" || !h.top) return "No known bird found";
  if (h.status === "uncertain") return `Uncertain, possibly ${h.top.common_name}`;
  return h.top.common_name;
}

export function HistoryPage() {
  const { history, remove, clear } = useHistory();

  return (
    <div className="mx-auto max-w-4xl px-5 pt-12 sm:px-8">
      <PageHeader title="Recent identifications">
        Photos you identified in this browser. They are stored on this device only.
      </PageHeader>

      {history.length === 0 ? (
        <EmptyState
          icon={<Clock className="size-6" />}
          title="No identifications yet"
          action={
            <Link to="/" className="rounded-full bg-forest px-6 py-3 font-medium text-paper hover:bg-forest-deep">
              Identify a bird
            </Link>
          }
        >
          Identify a photo and it will appear here so you can find it again.
        </EmptyState>
      ) : (
        <>
          <div className="mb-4 flex justify-end">
            <button
              type="button"
              onClick={() => {
                if (window.confirm("Clear all recent identifications from this browser?")) clear();
              }}
              className="inline-flex items-center gap-2 rounded-full px-4 py-2 text-sm font-medium text-danger hover:bg-danger/10"
            >
              <Trash2 className="size-4" aria-hidden /> Clear history
            </button>
          </div>
          <ul className="divide-y divide-sand overflow-hidden rounded-[28px] border border-sand bg-white">
            {history.map((h) => {
              const to = h.status !== "unrecognized" && h.top?.bird_id != null ? `/birds/${h.top.bird_id}` : null;
              const inner = (
                <>
                  {h.thumbnail ? (
                    <img src={h.thumbnail} alt="" className="size-16 shrink-0 rounded-2xl bg-sand object-cover" />
                  ) : (
                    <div className="flex size-16 shrink-0 items-center justify-center rounded-2xl bg-sand text-forest/60">
                      <ImageOff className="size-5" aria-hidden />
                    </div>
                  )}
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-semibold text-forest">{statusText(h)}</p>
                    {h.top?.scientific_name && h.status !== "unrecognized" && (
                      <p className="truncate font-serif italic text-forest-deep/65">{h.top.scientific_name}</p>
                    )}
                    <p className="mt-0.5 text-xs text-forest-deep/55">
                      {dateFmt.format(new Date(h.createdAt))}
                      {h.top && h.status !== "unrecognized" && `, ${Math.round(h.top.confidence * 100)}% confidence`}
                      {h.isDemo && ", demo data"}
                    </p>
                  </div>
                </>
              );
              return (
                <li key={h.id} className="flex items-center gap-2 pr-3">
                  {to ? (
                    <Link to={to} className="flex min-w-0 flex-1 items-center gap-4 p-4 transition hover:bg-sand/40">{inner}</Link>
                  ) : (
                    <div className="flex min-w-0 flex-1 items-center gap-4 p-4">{inner}</div>
                  )}
                  <button
                    type="button"
                    onClick={() => remove(h.id)}
                    aria-label="Remove from history"
                    className="flex size-10 shrink-0 items-center justify-center rounded-full text-forest-deep/50 hover:bg-danger/10 hover:text-danger"
                  >
                    <Trash2 className="size-4" aria-hidden />
                  </button>
                </li>
              );
            })}
          </ul>
        </>
      )}
    </div>
  );
}
