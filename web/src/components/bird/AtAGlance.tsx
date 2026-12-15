import { Feather, Hourglass, MapPinned } from "lucide-react";
import type { ReactNode } from "react";
import type { BirdDetail, ConservationCode } from "../../types/bird";
import { conservationLabel } from "./ConservationBadge";

/**
 * How rare a species is, read from its IUCN Red List category.
 * IUCN puts "widespread and abundant" species in Least Concern; the threatened
 * categories (VU, EN, CR) mean a small population, a small range or a fast
 * decline. It is a global measure: a bird can still be scarce in one area.
 */
const RARITY: Record<ConservationCode, { level: string; meaning: string }> = {
  LC: { level: "Not rare", meaning: "Widespread and abundant; not at risk of extinction" },
  NT: { level: "Of some concern", meaning: "Close to qualifying as threatened, often because numbers are falling" },
  VU: { level: "Rare or declining", meaning: "High risk of extinction in the wild" },
  EN: { level: "Very rare", meaning: "Very high risk of extinction in the wild" },
  CR: { level: "Extremely rare", meaning: "Extremely high risk of extinction in the wild" },
  EW: { level: "Extinct in the wild", meaning: "Survives only in captivity" },
  EX: { level: "Extinct", meaning: "No individuals remain" },
  DD: { level: "Unknown", meaning: "Not enough data to assess" },
  NE: { level: "Unknown", meaning: "Not yet assessed" },
};

/** Least to most at risk; the meter highlights the bird's position. */
const SCALE: ConservationCode[] = ["LC", "NT", "VU", "EN", "CR"];
const SCALE_COLOURS = ["bg-moss", "bg-[#d9b84a]", "bg-[#e08a3c]", "bg-[#d0582f]", "bg-danger"];

export function RarityMeter({ code }: { code: ConservationCode }) {
  const r = RARITY[code];
  const pos = SCALE.indexOf(code);
  return (
    <div className="rounded-2xl bg-paper px-4 py-4 sm:col-span-2">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <p className="text-xs font-medium text-forest-deep/60">How rare is it? (IUCN Red List, worldwide)</p>
        <p className="text-xs text-forest-deep/60">{conservationLabel(code)}</p>
      </div>
      <p className="mt-1 font-display text-2xl font-semibold tracking-tight text-forest">{r.level}</p>
      <p className="text-[0.95rem] text-forest-deep/75">{r.meaning}</p>
      {pos >= 0 && (
        <div className="mt-3" role="img" aria-label={`Rarity scale: ${pos + 1} of ${SCALE.length}, ${conservationLabel(code)}`}>
          <div className="flex gap-1">
            {SCALE.map((c, i) => (
              <span key={c} className={`h-2.5 flex-1 rounded-full ${i === pos ? SCALE_COLOURS[i] : "bg-sand-deep/60"}`} />
            ))}
          </div>
          <div className="mt-1 flex justify-between text-[11px] text-forest-deep/55">
            <span>Common</span>
            <span>Extremely rare</span>
          </div>
        </div>
      )}
    </div>
  );
}

const years = (n: number) => `${Number.isInteger(n) ? n : n.toFixed(1)} years`;

function Item({ icon, label, children }: { icon: ReactNode; label: string; children: ReactNode }) {
  return (
    <div className="flex gap-3 rounded-2xl bg-paper px-4 py-3.5">
      <span className="mt-0.5 text-moss" aria-hidden>{icon}</span>
      <div className="min-w-0">
        <dt className="text-xs font-medium text-forest-deep/60">{label}</dt>
        <dd className="mt-0.5 text-[0.95rem] leading-snug text-forest-deep">{children}</dd>
      </div>
    </div>
  );
}

/** Key facts about a species in one compact grid. Missing facts are left out. */
export function AtAGlance({ bird, showRange = true }: { bird: BirdDetail; showRange?: boolean }) {
  const status = bird.conservation_status;
  const life = bird.lifespan;
  const range = bird.distribution ?? bird.native_range;
  const shortRange = range && range.length > 180 ? `${range.slice(0, 180).replace(/\s+\S*$/, "")}…` : range;

  const items: ReactNode[] = [];
  if (status) items.push(<RarityMeter key="rarity" code={status.code} />);
  if (life && (life.typical_years || life.max_recorded_years || life.text)) {
    items.push(
      <Item key="life" icon={<Hourglass className="size-5" />} label="Lifespan">
        {life.typical_years ? <span className="block">Typically about {years(life.typical_years)}</span> : null}
        {life.max_recorded_years ? (
          <span className="block">
            Oldest on record: <span className="font-semibold">{years(life.max_recorded_years)}</span>
            {life.max_recorded_in === "wild" && " (in the wild)"}
            {life.max_recorded_in === "captivity" && " (in captivity)"}
          </span>
        ) : null}
        {life.text ? (
          <q className={`mt-1 block font-serif ${life.max_recorded_years ? "text-sm text-forest-deep/70" : "text-forest-deep/85"}`}>
            {life.text}
          </q>
        ) : null}
      </Item>,
    );
  }
  if (bird.family || bird.order) {
    items.push(
      <Item key="family" icon={<Feather className="size-5" />} label="Family">
        {bird.family || "Unknown"}
        {bird.order && <span className="block text-forest-deep/70">Order {bird.order}</span>}
      </Item>,
    );
  }
  if (showRange && shortRange) {
    items.push(
      <Item key="range" icon={<MapPinned className="size-5" />} label="Where it lives">
        {shortRange}
      </Item>,
    );
  }
  if (items.length === 0) return null;

  return (
    <dl className="grid gap-3 sm:grid-cols-2" aria-label={`${bird.common_name} at a glance`}>
      {items}
    </dl>
  );
}
