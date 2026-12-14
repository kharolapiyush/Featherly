import { RefreshCw, X } from "lucide-react";
import type { SelectedImage } from "../../hooks/useImageUpload";
import { formatMb } from "../../lib/validateImage";
import { ViewfinderCorners } from "./ViewfinderCorners";
import type { ReactNode } from "react";

interface ImagePreviewProps {
  image: SelectedImage;
  /** Model is running: dims the photo and shows the scanning line. */
  busy: boolean;
  onRemove: () => void;
  onReplace: () => void;
  /** Overlay content, e.g. progress. */
  children?: ReactNode;
}

export function ImagePreview({ image, busy, onRemove, onReplace, children }: ImagePreviewProps) {
  return (
    <figure className="overflow-hidden rounded-[28px] bg-forest-deep">
      {/* Photo area: corners, scan line and progress are positioned inside it */}
      <div className="relative">
        <img
          src={image.previewUrl}
          alt="Your selected bird photograph"
          className={`mx-auto max-h-[460px] w-full object-contain transition duration-500 ${busy ? "opacity-70" : ""}`}
        />
        <ViewfinderCorners active={busy} light />

        {busy && (
          <div aria-hidden className="pointer-events-none absolute inset-0 overflow-hidden">
            <div className="animate-scan h-1/2 w-full bg-gradient-to-b from-transparent via-sky/30 to-transparent" />
          </div>
        )}

        {children}
      </div>

      <figcaption className="flex flex-wrap items-center justify-between gap-3 bg-forest-deep px-5 py-3 text-sm text-paper/85">
        <span className="min-w-0 truncate">
          {image.file.name}
          <span className="ml-2 text-paper/55">
            {image.width}×{image.height}, {formatMb(image.file.size)}
          </span>
        </span>
        <span className="flex gap-2">
          <button
            type="button"
            onClick={onReplace}
            disabled={busy}
            className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3.5 py-1.5 font-medium text-paper transition hover:bg-white/20 disabled:opacity-40"
          >
            <RefreshCw className="size-4" aria-hidden /> Replace
          </button>
          <button
            type="button"
            onClick={onRemove}
            disabled={busy}
            className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3.5 py-1.5 font-medium text-paper transition hover:bg-white/20 disabled:opacity-40"
          >
            <X className="size-4" aria-hidden /> Remove
          </button>
        </span>
      </figcaption>
    </figure>
  );
}
