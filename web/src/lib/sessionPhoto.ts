/**
 * Keeps the most recently identified photo for this browser tab, so the
 * bird profile page can show the user's own picture. It lives outside
 * React so it survives navigating away from the home page.
 */
let current: { url: string; birdId: number | null } | null = null;

export function setSessionPhoto(file: File, birdId: number | null) {
  if (current) URL.revokeObjectURL(current.url);
  current = { url: URL.createObjectURL(file), birdId };
}

export function getSessionPhoto(birdId: number): string | null {
  return current && current.birdId === birdId ? current.url : null;
}
