import { CircleHelp, ImageOff, RotateCcw } from "lucide-react";
import { Link } from "react-router-dom";
import type { PredictResponse, Prediction } from "../../types/bird";
import { AtAGlance } from "../bird/AtAGlance";
import { ConservationBadge } from "../bird/ConservationBadge";
import { FavouriteButton } from "../bird/FavouriteButton";
import { DemoNotice } from "../DemoNotice";

const pct = (c: number) => `${Math.round(c * 100)}%`;

function ConfidenceBar({ value, strong = false }: { value: number; strong?: boolean }) {
  return (
    <div className="h-2 w-full overflow-hidden rounded-full bg-sand" aria-hidden>
      <div
        className={`h-full rounded-full ${strong ? "bg-forest" : "bg-moss/70"}`}
        style={{ width: `${Math.max(2, value * 100)}%` }}
      />
    </div>
  );
}

function TopPredictions({ predictions, title }: { predictions: Prediction[]; title: string }) {
  if (predictions.length === 0) return null;
  return (
    <div>
      <h3 className="mb-3 text-sm font-semibold text-forest-deep/70">{title}</h3>
      <ol className="space-y-3">
        {predictions.map((p, i) => {
          const body = (
            <>
              <div className="flex items-baseline justify-between gap-3">
                <span className="min-w-0">
                  <span className="font-medium text-forest-deep">{p.common_name}</span>
                  {p.scientific_name && (
                    <span className="ml-2 font-serif text-[0.95rem] italic text-forest-deep/65">{p.scientific_name}</span>
                  )}
                </span>
                <span className="shrink-0 tabular-nums text-sm font-semibold text-forest">{pct(p.confidence)}</span>
              </div>
              <div className="mt-1.5">
                <ConfidenceBar value={p.confidence} strong={i === 0} />
              </div>
            </>
          );
          return (
            <li key={`${p.class_name}-${i}`}>
              {p.bird_id != null ? (
                <Link to={`/birds/${p.bird_id}`} className="block rounded-xl px-3 py-2 transition hover:bg-sand/60">
                  {body}
                </Link>
              ) : (
                <div className="px-3 py-2">{body}</div>
              )}
            </li>
          );
        })}
      </ol>
    </div>
  );
}

interface ResultPanelProps {
  result: PredictResponse;
  onTryAnother: () => void;
}

/** What the user sees after "Identify bird". Handles all three statuses. */
export function ResultPanel({ result, onTryAnother }: ResultPanelProps) {
  const top = result.predictions[0];

  return (
    <section aria-live="polite" className="page-enter rounded-[28px] border border-sand-deep bg-white p-6 sm:p-8">
      {result.is_demo && (
        <div className="mb-6">
          <DemoNotice>
            Your photo was not analysed. The species below are sample records shown to preview the result layout.
          </DemoNotice>
        </div>
      )}

      {result.status === "identified" && top && (
        <>
          <p className="text-sm font-medium text-moss">Most likely species</p>
          <h2 className="mt-1 font-display text-4xl font-semibold tracking-tight text-forest sm:text-5xl">
            {top.common_name}
          </h2>
          {top.scientific_name && (
            <p className="mt-1 font-serif text-2xl italic text-forest-deep/80">{top.scientific_name}</p>
          )}

          <div className="mt-5 flex flex-wrap items-center gap-3">
            <span className="rounded-full bg-forest px-3.5 py-1.5 text-sm font-semibold text-paper tabular-nums">
              {pct(top.confidence)} confidence
            </span>
            {result.bird?.conservation_status && (
              <ConservationBadge code={result.bird.conservation_status.code} size="md" />
            )}
            {result.bird && <FavouriteButton bird={result.bird} />}
          </div>

          {result.bird?.description && (
            <p className="mt-5 max-w-prose font-serif text-lg leading-relaxed text-forest-deep/85">
              {result.bird.description}
            </p>
          )}

          {result.bird && (
            <div className="mt-6">
              <AtAGlance bird={result.bird} />
            </div>
          )}

          <div className="mt-7 border-t border-sand pt-6">
            <TopPredictions predictions={result.predictions} title="Top predictions" />
          </div>
        </>
      )}

      {result.status === "uncertain" && (
        <>
          <div className="flex items-center gap-3 text-forest">
            <CircleHelp className="size-7" aria-hidden />
            <h2 className="font-display text-3xl font-semibold tracking-tight">Not sure about this one</h2>
          </div>
          <p className="mt-3 max-w-prose text-forest-deep/80">
            The model couldn't match this photo to one species with enough confidence. A closer, sharper photo with
            the whole bird in view usually helps. These are its best guesses:
          </p>
          <div className="mt-6">
            <TopPredictions predictions={result.predictions} title="Possible matches" />
          </div>
        </>
      )}

      {result.status === "unrecognized" && (
        <>
          <div className="flex items-center gap-3 text-forest">
            <ImageOff className="size-7" aria-hidden />
            <h2 className="font-display text-3xl font-semibold tracking-tight">No known bird found</h2>
          </div>
          <p className="mt-3 max-w-prose text-forest-deep/80">
            This photo doesn't look like any species the model was trained on. It may not contain a bird, or the bird
            may be too small, blurred or partly hidden.
          </p>
        </>
      )}

      <div className="mt-8 flex flex-wrap gap-3">
        {result.status === "identified" && top?.bird_id != null && (
          <Link
            to={`/birds/${top.bird_id}`}
            className="inline-flex items-center gap-2 rounded-full bg-forest px-6 py-3 font-medium text-paper transition hover:bg-forest-deep"
          >
            View full profile
          </Link>
        )}
        <button
          type="button"
          onClick={onTryAnother}
          className="inline-flex items-center gap-2 rounded-full border border-sand-deep px-6 py-3 font-medium text-forest transition hover:bg-sand/60"
        >
          <RotateCcw className="size-4" aria-hidden /> Identify another photo
        </button>
      </div>

      {result.model_version !== "demo" && (
        <p className="mt-6 text-xs text-forest-deep/50">Model version {result.model_version}</p>
      )}
    </section>
  );
}
