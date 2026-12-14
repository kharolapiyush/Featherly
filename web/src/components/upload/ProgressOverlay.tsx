import { X } from "lucide-react";
import type { IdentifyState } from "../../hooks/useIdentify";

/** Upload progress, then "identifying" while the server runs the model. */
export function ProgressOverlay({ state, onCancel }: { state: IdentifyState; onCancel: () => void }) {
  if (state.phase !== "uploading" && state.phase !== "processing") return null;

  const uploading = state.phase === "uploading";
  const label = uploading ? `Uploading photo, ${state.progress}%` : "Identifying the bird";

  return (
    <div className="absolute inset-x-4 bottom-4 sm:inset-x-8 sm:bottom-8">
      <div role="status" aria-live="polite" className="rounded-2xl bg-paper/95 px-5 py-4 shadow-lg backdrop-blur">
        <div className="flex items-center justify-between gap-4">
          <p className="font-medium text-forest">{label}</p>
          <button
            type="button"
            onClick={onCancel}
            className="inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-sm text-forest-deep/70 hover:bg-sand"
          >
            <X className="size-4" aria-hidden /> Cancel
          </button>
        </div>
        <div className="mt-3 h-2 overflow-hidden rounded-full bg-sand">
          {uploading ? (
            <div
              className="h-full rounded-full bg-forest transition-[width] duration-200"
              style={{ width: `${state.progress}%` }}
            />
          ) : (
            // Indeterminate: we can't know how long the model will take
            <div className="animate-slide h-full w-1/3 rounded-full bg-sky-deep" />
          )}
        </div>
      </div>
    </div>
  );
}
