import { useCallback, useRef, useState } from "react";
import { predictBird } from "../api/predict";
import { ApiError } from "../api/client";
import type { PredictResponse } from "../types/bird";

export type IdentifyState =
  | { phase: "idle" }
  | { phase: "uploading"; progress: number }
  | { phase: "processing" }
  | { phase: "done"; result: PredictResponse }
  | { phase: "error"; message: string };

/**
 * The identification request as a small state machine:
 * idle -> uploading -> processing -> done | error
 */
export function useIdentify() {
  const [state, setState] = useState<IdentifyState>({ phase: "idle" });
  const controller = useRef<AbortController | null>(null);

  const identify = useCallback(async (file: File): Promise<PredictResponse | null> => {
    controller.current?.abort();
    const ctrl = new AbortController();
    controller.current = ctrl;
    setState({ phase: "uploading", progress: 0 });

    try {
      const result = await predictBird(file, {
        signal: ctrl.signal,
        onUploadProgress: (progress) => setState({ phase: "uploading", progress }),
        onProcessing: () => setState({ phase: "processing" }),
      });
      setState({ phase: "done", result });
      return result;
    } catch (err) {
      if ((err as Error).name === "AbortError") {
        setState({ phase: "idle" });
      } else {
        const message =
          err instanceof ApiError ? err.message : "Something went wrong while identifying this photo. Try again.";
        setState({ phase: "error", message });
      }
      return null;
    } finally {
      if (controller.current === ctrl) controller.current = null;
    }
  }, []);

  const cancel = useCallback(() => controller.current?.abort(), []);

  const reset = useCallback(() => {
    controller.current?.abort();
    setState({ phase: "idle" });
  }, []);

  return { state, identify, cancel, reset };
}
