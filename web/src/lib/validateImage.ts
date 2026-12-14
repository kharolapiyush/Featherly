import { config } from "../config";

export type ValidationResult =
  | { ok: true; width: number; height: number }
  | { ok: false; error: string };

function formatMb(bytes: number): string {
  return `${(bytes / (1024 * 1024)).toFixed(bytes < 1024 * 1024 ? 2 : 1)} MB`;
}

/** Read the real pixel size; this also proves the file is a decodable image. */
function readDimensions(file: File): Promise<{ width: number; height: number }> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      resolve({ width: img.naturalWidth, height: img.naturalHeight });
      URL.revokeObjectURL(url);
    };
    img.onerror = () => {
      reject(new Error("decode"));
      URL.revokeObjectURL(url);
    };
    img.src = url;
  });
}

/**
 * Check a file before we accept it: type, extension, size, and that the
 * browser can actually open it. The backend validates again: never trust
 * the browser alone.
 */
export async function validateImage(file: File): Promise<ValidationResult> {
  const name = file.name.toLowerCase();
  const extOk = config.acceptedExtensions.some((ext) => name.endsWith(ext));
  // Some systems report an empty MIME type; then we rely on the extension
  // plus the decode check below.
  const typeOk = (config.acceptedTypes as readonly string[]).includes(file.type) || (file.type === "" && extOk);

  if (!typeOk || !extOk) {
    const ext = name.includes(".") ? name.slice(name.lastIndexOf(".")) : "this file";
    return {
      ok: false,
      error: `${ext} files aren't supported. Choose a JPG, PNG or WEBP photo.`,
    };
  }
  if (file.size === 0) {
    return { ok: false, error: "This file is empty. Choose another photo." };
  }
  if (file.size > config.maxUploadBytes) {
    return {
      ok: false,
      error: `This photo is ${formatMb(file.size)}. The limit is ${formatMb(config.maxUploadBytes)}; try a smaller or compressed copy.`,
    };
  }

  try {
    const { width, height } = await readDimensions(file);
    if (Math.min(width, height) < config.minImageSide) {
      return {
        ok: false,
        error: `This image is only ${width}×${height} pixels. Use a photo at least ${config.minImageSide} pixels on each side.`,
      };
    }
    return { ok: true, width, height };
  } catch {
    return { ok: false, error: "This file can't be opened as an image. It may be damaged; try another photo." };
  }
}

export { formatMb };
