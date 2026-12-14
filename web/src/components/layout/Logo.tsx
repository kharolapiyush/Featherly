/** Avestra mark: a single feather stroke with a sky-blue eye. */
export function Logo({ className = "" }: { className?: string }) {
  return (
    <span className={`inline-flex items-center gap-2.5 ${className}`}>
      <svg viewBox="0 0 32 32" className="size-9" aria-hidden>
        <rect width="32" height="32" rx="9" fill="#1F4D3A" />
        <path
          d="M9 23c6-1 11-6 13-14-5 1-10 5-12 11"
          fill="none"
          stroke="#FAFAF6"
          strokeWidth="2.2"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
        <circle cx="21.5" cy="10.5" r="1.6" fill="#CFE3EE" />
      </svg>
      <span className="font-display text-xl font-semibold tracking-tight text-forest">
        Avestra <span className="font-normal text-forest/60">AI</span>
      </span>
    </span>
  );
}
