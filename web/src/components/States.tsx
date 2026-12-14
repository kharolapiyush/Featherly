import { AlertTriangle, Loader2 } from "lucide-react";
import type { ReactNode } from "react";

export function LoadingState({ label }: { label: string }) {
  return (
    <div role="status" className="flex flex-col items-center justify-center gap-3 py-24 text-forest">
      <Loader2 className="size-8 animate-spin" aria-hidden />
      <p className="text-sm text-forest-deep/70">{label}</p>
    </div>
  );
}

export function ErrorState({ title, message, onRetry }: { title: string; message: string; onRetry?: () => void }) {
  return (
    <div role="alert" className="mx-auto flex max-w-md flex-col items-center px-5 py-24 text-center">
      <AlertTriangle className="size-9 text-danger" aria-hidden />
      <h1 className="mt-4 font-display text-2xl font-semibold text-forest">{title}</h1>
      <p className="mt-2 text-forest-deep/75">{message}</p>
      {onRetry && (
        <button type="button" onClick={onRetry} className="mt-6 rounded-full bg-forest px-6 py-2.5 font-medium text-paper hover:bg-forest-deep">
          Try again
        </button>
      )}
    </div>
  );
}

export function EmptyState({ icon, title, children, action }: { icon: ReactNode; title: string; children: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center rounded-[28px] border border-dashed border-sand-deep bg-white/60 px-6 py-16 text-center">
      <div className="flex size-14 items-center justify-center rounded-full bg-sand text-forest">{icon}</div>
      <h2 className="mt-4 font-display text-xl font-semibold text-forest">{title}</h2>
      <p className="mt-2 max-w-sm text-forest-deep/70">{children}</p>
      {action && <div className="mt-6">{action}</div>}
    </div>
  );
}

/** Shared page heading block for secondary pages. */
export function PageHeader({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <header className="mb-10">
      <h1 className="font-display text-4xl font-semibold tracking-[-0.025em] text-forest sm:text-5xl">{title}</h1>
      {children && <p className="mt-3 max-w-2xl font-serif text-xl leading-relaxed text-forest-deep/75">{children}</p>}
    </header>
  );
}
