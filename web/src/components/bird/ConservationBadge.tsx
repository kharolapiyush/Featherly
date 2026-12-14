import type { ConservationCode } from "../../types/bird";

const LABELS: Record<ConservationCode, string> = {
  LC: "Least Concern",
  NT: "Near Threatened",
  VU: "Vulnerable",
  EN: "Endangered",
  CR: "Critically Endangered",
  EW: "Extinct in the Wild",
  EX: "Extinct",
  DD: "Data Deficient",
  NE: "Not Evaluated",
};

// Calm for low risk, warmer as risk increases. Text colours keep 4.5:1 contrast.
const STYLES: Record<ConservationCode, string> = {
  LC: "bg-moss/15 text-forest",
  NT: "bg-[#efe3b8] text-[#5c4a10]",
  VU: "bg-[#f6d9b0] text-[#6b3f07]",
  EN: "bg-[#f4c7b5] text-[#7a2a12]",
  CR: "bg-danger text-white",
  EW: "bg-forest-deep text-paper",
  EX: "bg-forest-deep text-paper",
  DD: "bg-sand text-forest-deep",
  NE: "bg-sand text-forest-deep",
};

export function conservationLabel(code: ConservationCode) {
  return LABELS[code];
}

export function ConservationBadge({ code, size = "sm" }: { code: ConservationCode; size?: "sm" | "md" }) {
  return (
    <span
      title={`IUCN Red List: ${LABELS[code]}`}
      className={`inline-flex items-center gap-1.5 rounded-full font-medium ${STYLES[code]} ${
        size === "md" ? "px-3.5 py-1.5 text-sm" : "px-2.5 py-0.5 text-xs"
      }`}
    >
      <span className="font-semibold">{code}</span>
      <span>{LABELS[code]}</span>
    </span>
  );
}
