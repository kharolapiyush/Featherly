import { ScanSearch } from "lucide-react";
import { useEffect, useRef } from "react";
import { useImageUpload } from "../../hooks/useImageUpload";
import { useIdentify } from "../../hooks/useIdentify";
import { useHistory } from "../../hooks/useLocalStore";
import { makeThumbnail } from "../../lib/thumbnail";
import { setSessionPhoto } from "../../lib/sessionPhoto";
import { Dropzone } from "../upload/Dropzone";
import { ImagePreview } from "../upload/ImagePreview";
import { ProgressOverlay } from "../upload/ProgressOverlay";
import { ResultPanel } from "./ResultPanel";

/**
 * The centrepiece: choose a photo -> preview -> Identify bird -> result.
 *
 * Two independent hooks do the work:
 *   useImageUpload  - choosing and validating the image
 *   useIdentify     - sending it to the backend
 * This component only wires them together.
 */
export function IdentifyExperience() {
  const upload = useImageUpload();
  const { state, identify, cancel, reset } = useIdentify();
  const { add: addToHistory } = useHistory();
  const resultRef = useRef<HTMLDivElement>(null);

  const busy = state.phase === "uploading" || state.phase === "processing";

  // A new image invalidates any old result.
  useEffect(() => {
    reset();
  }, [upload.image, reset]);

  // Paste an image from the clipboard (Ctrl/Cmd + V) anywhere on the page.
  const { acceptFiles } = upload;
  useEffect(() => {
    const onPaste = (e: ClipboardEvent) => {
      const files = e.clipboardData?.files;
      if (files && files.length > 0 && !busy) void acceptFiles(files);
    };
    window.addEventListener("paste", onPaste);
    return () => window.removeEventListener("paste", onPaste);
  }, [acceptFiles, busy]);

  // Stop the browser from opening a file that is dropped outside the zone.
  useEffect(() => {
    const block = (e: DragEvent) => {
      if (e.dataTransfer?.types.includes("Files")) e.preventDefault();
    };
    window.addEventListener("dragover", block);
    window.addEventListener("drop", block);
    return () => {
      window.removeEventListener("dragover", block);
      window.removeEventListener("drop", block);
    };
  }, []);

  async function handleIdentify() {
    if (!upload.image || busy) return;
    const image = upload.image;
    const result = await identify(image.file);
    if (!result) return;

    const top = result.predictions[0] ?? null;
    setSessionPhoto(image.file, result.status === "identified" ? (top?.bird_id ?? null) : null);
    addToHistory({
      thumbnail: await makeThumbnail(image.previewUrl),
      status: result.status,
      top,
      isDemo: Boolean(result.is_demo),
    });
    // Bring the result into view on small screens.
    requestAnimationFrame(() => resultRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }));
  }

  function tryAnother() {
    upload.clear();
    reset();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  return (
    <div className="space-y-6">
      {!upload.image ? (
        <Dropzone upload={upload} />
      ) : (
        <>
          <input {...upload.inputProps} />
          {/* Dropping a new photo on the preview replaces it */}
          <div
            {...(busy ? {} : upload.dropzoneProps)}
            className={`rounded-[30px] transition ${upload.isDragging ? "ring-4 ring-sky-deep ring-offset-4 ring-offset-paper" : ""}`}
          >
            <ImagePreview image={upload.image} busy={busy} onRemove={upload.clear} onReplace={upload.openFilePicker}>
              <ProgressOverlay state={state} onCancel={cancel} />
            </ImagePreview>
          </div>

          {upload.error && (
            <p role="alert" className="rounded-xl bg-danger/10 px-4 py-3 text-sm font-medium text-danger">
              {upload.error}
            </p>
          )}

          {state.phase !== "done" && (
            <div className="flex flex-col items-center gap-3 sm:flex-row sm:justify-center">
              <button
                type="button"
                onClick={handleIdentify}
                disabled={busy}
                className="inline-flex w-full items-center justify-center gap-2.5 rounded-full bg-forest px-9 py-4 text-lg font-semibold text-paper shadow-[0_10px_30px_-12px_rgba(31,77,58,0.8)] transition hover:bg-forest-deep active:scale-[0.98] disabled:cursor-wait disabled:opacity-70 sm:w-auto"
              >
                <ScanSearch className="size-5" aria-hidden />
                {busy ? "Identifying…" : state.phase === "error" ? "Try again" : "Identify bird"}
              </button>
            </div>
          )}

          {state.phase === "error" && (
            <p role="alert" className="text-center text-sm font-medium text-danger">
              {state.message}
            </p>
          )}
        </>
      )}

      <div ref={resultRef} className="scroll-mt-24">
        {state.phase === "done" && <ResultPanel result={state.result} onTryAnother={tryAnother} />}
      </div>
    </div>
  );
}
