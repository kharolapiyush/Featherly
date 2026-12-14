import { config } from "../config";
import type { PredictResponse } from "../types/bird";
import { ApiError, apiUrl, readErrorDetail } from "./client";
import { demoPredict } from "./demo";

export interface PredictOptions {
  /** Called with 0-100 while the image uploads. */
  onUploadProgress?: (percent: number) => void;
  /** Called once the upload finished and the server is running the model. */
  onProcessing?: () => void;
  signal?: AbortSignal;
}

/**
 * Send an image to POST /predict.
 *
 * We use XMLHttpRequest instead of fetch() because fetch cannot report
 * upload progress. The function knows nothing about drag-and-drop or the
 * UI; it only takes a File and returns the server's answer.
 */
export function predictBird(file: File, options: PredictOptions = {}): Promise<PredictResponse> {
  if (config.demoMode) return demoPredict(file, options);

  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    const form = new FormData();
    form.append("file", file); // FastAPI: `file: UploadFile`

    xhr.open("POST", apiUrl("/predict"));
    xhr.responseType = "json";
    xhr.setRequestHeader("Accept", "application/json");

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable) {
        options.onUploadProgress?.(Math.round((event.loaded / event.total) * 100));
      }
    };
    xhr.upload.onload = () => options.onProcessing?.();

    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300 && xhr.response) {
        resolve(xhr.response as PredictResponse);
      } else if (xhr.status === 413) {
        reject(new ApiError("This image is larger than the server accepts.", 413));
      } else {
        reject(
          new ApiError(
            readErrorDetail(xhr.response, `Identification failed (${xhr.status}). Try another photo.`),
            xhr.status,
          ),
        );
      }
    };
    xhr.onerror = () =>
      reject(new ApiError("Can't reach the Avestra server. Check that the backend is running."));
    xhr.onabort = () => reject(new DOMException("Cancelled", "AbortError"));

    options.signal?.addEventListener("abort", () => xhr.abort());
    xhr.send(form);
  });
}
