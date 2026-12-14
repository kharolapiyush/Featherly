import { useCallback, useSyncExternalStore } from "react";
import type { BirdSummary, Prediction, PredictStatus } from "../types/bird";

/*
  Favourites and history are stored in the browser (localStorage) until
  user accounts exist. Then they move to the backend's /history and
  favourites endpoints, and only this file needs to change.
*/

const EVENT = "avestra:store";

function read<T>(key: string, fallback: T): T {
  try {
    const raw = localStorage.getItem(key);
    return raw ? (JSON.parse(raw) as T) : fallback;
  } catch {
    return fallback;
  }
}

function write<T>(key: string, value: T) {
  try {
    localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // Storage full or blocked (private mode). The app still works without it.
  }
  window.dispatchEvent(new Event(EVENT));
}

// useSyncExternalStore needs a stable snapshot, so cache the raw string.
function useStoredList<T>(key: string): [T[], (next: T[]) => void] {
  const subscribe = useCallback((cb: () => void) => {
    window.addEventListener(EVENT, cb);
    window.addEventListener("storage", cb); // other tabs
    return () => {
      window.removeEventListener(EVENT, cb);
      window.removeEventListener("storage", cb);
    };
  }, []);
  const raw = useSyncExternalStore(subscribe, () => localStorage.getItem(key) ?? "[]");
  const list = parseCached<T>(raw);
  const set = useCallback((next: T[]) => write(key, next), [key]);
  return [list, set];
}

const parseCache = new Map<string, unknown[]>();
function parseCached<T>(raw: string): T[] {
  let v = parseCache.get(raw);
  if (!v) {
    try {
      v = JSON.parse(raw) as unknown[];
    } catch {
      v = [];
    }
    parseCache.clear();
    parseCache.set(raw, v);
  }
  return v as T[];
}

/* ---------------- Favourites ---------------- */

const FAV_KEY = "avestra:favourites";

export function useFavourites() {
  const [favourites, setFavourites] = useStoredList<BirdSummary>(FAV_KEY);

  const isFavourite = useCallback((id: number) => favourites.some((b) => b.id === id), [favourites]);

  const toggle = useCallback(
    (bird: BirdSummary) => {
      const current = read<BirdSummary[]>(FAV_KEY, []);
      const exists = current.some((b) => b.id === bird.id);
      const { id, common_name, scientific_name, family, image_url, conservation_code } = bird;
      setFavourites(
        exists
          ? current.filter((b) => b.id !== bird.id)
          : [{ id, common_name, scientific_name, family, image_url, conservation_code }, ...current],
      );
    },
    [setFavourites],
  );

  return { favourites, isFavourite, toggle };
}

/* ---------------- History ---------------- */

const HISTORY_KEY = "avestra:history";
const HISTORY_LIMIT = 30;

export interface HistoryEntry {
  id: string;
  createdAt: string;
  thumbnail: string | null;
  status: PredictStatus;
  top: Prediction | null;
  isDemo: boolean;
}

export function useHistory() {
  const [history, setHistory] = useStoredList<HistoryEntry>(HISTORY_KEY);

  const add = useCallback(
    (entry: Omit<HistoryEntry, "id" | "createdAt">) => {
      const current = read<HistoryEntry[]>(HISTORY_KEY, []);
      const full: HistoryEntry = { ...entry, id: crypto.randomUUID(), createdAt: new Date().toISOString() };
      setHistory([full, ...current].slice(0, HISTORY_LIMIT));
    },
    [setHistory],
  );

  const remove = useCallback(
    (id: string) => setHistory(read<HistoryEntry[]>(HISTORY_KEY, []).filter((h) => h.id !== id)),
    [setHistory],
  );

  const clear = useCallback(() => setHistory([]), [setHistory]);

  return { history, add, remove, clear };
}
