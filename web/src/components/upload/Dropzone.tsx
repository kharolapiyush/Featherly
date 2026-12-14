import { ImageUp, Loader2 } from "lucide-react";
import type { useImageUpload } from "../../hooks/useImageUpload";
import { formatMb } from "../../lib/validateImage";
import { config } from "../../config";
import { ViewfinderCorners } from "./ViewfinderCorners";

type Upload = ReturnType<typeof useImageUpload>;

interface DropzoneProps {
  upload: Upload;
}

/**
 * The empty state of the upload area: a large "viewfinder" the user can
 * drop a photo onto, click, or browse from. The corners close in while a
 * file is dragged over it.
 */
export function Dropzone({ upload }: DropzoneProps) {
  const { isDragging, isChecking, error, dropzoneProps, inputProps, openFilePicker } = upload;

  return (
    <div
      {...dropzoneProps}
      onClick={openFilePicker}
      className={[
        "group relative flex min-h-[340px] cursor-pointer flex-col items-center justify-center overflow-hidden rounded-[28px] border-2 border-dashed px-6 py-12 text-center transition-colors duration-200 sm:min-h-[400px]",
        isDragging
          ? "border-sky-deep bg-sky/60"
          : error
            ? "border-danger/60 bg-white/70"
            : "border-sand-deep bg-white/70 hover:border-forest/50 hover:bg-white",
      ].join(" ")}
    >
      <input {...inputProps} />
      <ViewfinderCorners active={isDragging} />

      <div
        className={[
          "mb-6 flex size-20 items-center justify-center rounded-full transition-transform duration-300",
          isDragging ? "scale-110 bg-sky-deep text-white" : "bg-sand text-forest group-hover:scale-105",
        ].join(" ")}
      >
        {isChecking ? <Loader2 className="size-9 animate-spin" aria-hidden /> : <ImageUp className="size-9" aria-hidden />}
      </div>

      <p className="font-display text-2xl font-semibold tracking-tight text-forest sm:text-3xl">
        {isDragging ? "Release to add your photo" : "Drop your bird photograph here"}
      </p>
      <p className="mt-2 text-base text-forest-deep/75">Drag and drop an image or browse your device</p>

      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation(); // the zone itself also opens the picker
          openFilePicker();
        }}
        className="mt-7 inline-flex items-center gap-2 rounded-full bg-forest px-7 py-3 text-base font-medium text-paper shadow-[0_6px_20px_-8px_rgba(31,77,58,0.7)] transition hover:bg-forest-deep active:scale-[0.98]"
      >
        Browse images
      </button>

      <p className="mt-5 text-sm text-forest-deep/60">
        Supports JPG, PNG and WEBP, up to {formatMb(config.maxUploadBytes)}. You can also paste an image.
      </p>

      {error && (
        <p role="alert" className="mt-5 max-w-md rounded-xl bg-danger/10 px-4 py-3 text-sm font-medium text-danger">
          {error}
        </p>
      )}
    </div>
  );
}
