import { useCallback, useEffect, useRef, useState } from "react";
import type { ChangeEvent, DragEvent } from "react";
import { validateImage } from "../lib/validateImage";

export interface SelectedImage {
  file: File;
  /** blob: URL for the <img> preview. Revoked automatically. */
  previewUrl: string;
  width: number;
  height: number;
}

/**
 * Everything about CHOOSING an image: drag-and-drop, the file picker,
 * paste, validation and the preview URL. It does not know about the
 * prediction API; that lives in useIdentify.
 */
export function useImageUpload() {
  const [image, setImage] = useState<SelectedImage | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [isChecking, setIsChecking] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  // dragenter/dragleave fire for every child element; counting them avoids
  // the highlight flickering when the pointer moves over the zone's text.
  const dragDepth = useRef(0);

  // Free the previous preview URL whenever the image changes or we unmount.
  useEffect(() => {
    return () => {
      if (image) URL.revokeObjectURL(image.previewUrl);
    };
  }, [image]);

  const acceptFiles = useCallback(async (files: FileList | File[] | null) => {
    const list = files ? Array.from(files) : [];
    if (list.length === 0) return;
    if (list.length > 1) {
      setError("Drop one photo at a time.");
      return;
    }
    const file = list[0];
    setIsChecking(true);
    const result = await validateImage(file);
    setIsChecking(false);
    if (!result.ok) {
      setError(result.error);
      return;
    }
    setError(null);
    setImage({ file, previewUrl: URL.createObjectURL(file), width: result.width, height: result.height });
  }, []);

  const openFilePicker = useCallback(() => inputRef.current?.click(), []);

  const clear = useCallback(() => {
    setImage(null);
    setError(null);
    if (inputRef.current) inputRef.current.value = "";
  }, []);

  const hasFiles = (e: DragEvent) => Array.from(e.dataTransfer.types).includes("Files");

  const dropzoneProps = {
    onDragEnter: (e: DragEvent) => {
      if (!hasFiles(e)) return;
      e.preventDefault();
      dragDepth.current += 1;
      setIsDragging(true);
    },
    onDragOver: (e: DragEvent) => {
      if (!hasFiles(e)) return;
      e.preventDefault(); // required, or the browser won't allow a drop
      e.dataTransfer.dropEffect = "copy";
    },
    onDragLeave: (e: DragEvent) => {
      if (!hasFiles(e)) return;
      dragDepth.current = Math.max(0, dragDepth.current - 1);
      if (dragDepth.current === 0) setIsDragging(false);
    },
    onDrop: (e: DragEvent) => {
      e.preventDefault();
      dragDepth.current = 0;
      setIsDragging(false);
      void acceptFiles(e.dataTransfer.files);
    },
  };

  const inputProps = {
    ref: inputRef,
    type: "file" as const,
    accept: "image/jpeg,image/png,image/webp,.jpg,.jpeg,.png,.webp",
    className: "sr-only",
    tabIndex: -1,
    "aria-hidden": true,
    onChange: (e: ChangeEvent<HTMLInputElement>) => {
      void acceptFiles(e.target.files);
      e.target.value = ""; // allow picking the same file again
    },
  };

  return {
    image,
    error,
    isDragging,
    isChecking,
    acceptFiles,
    openFilePicker,
    clear,
    dropzoneProps,
    inputProps,
  };
}
