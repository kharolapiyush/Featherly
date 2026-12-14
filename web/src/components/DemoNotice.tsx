import { FlaskConical } from "lucide-react";
import type { ReactNode } from "react";

/** Shown wherever demo data appears, so it is never mistaken for a real result. */
export function DemoNotice({ children }: { children?: ReactNode }) {
  return (
    <div role="note" className="flex items-start gap-3 rounded-2xl border border-sky-deep/25 bg-sky/50 px-4 py-3 text-sm text-forest-deep">
      <FlaskConical className="mt-0.5 size-4 shrink-0 text-sky-deep" aria-hidden />
      <p>
        <strong className="font-semibold">Demo data.</strong>{" "}
        {children ?? "No backend is connected, so this is sample content for previewing the layout, not a real result."}
      </p>
    </div>
  );
}
