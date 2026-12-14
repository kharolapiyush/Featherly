import { Link } from "react-router-dom";
import type { BirdSummary } from "../../types/bird";
import { BirdImage } from "./BirdImage";
import { ConservationBadge } from "./ConservationBadge";
import { FavouriteButton } from "./FavouriteButton";

export function BirdCard({ bird }: { bird: BirdSummary }) {
  return (
    <Link
      to={`/birds/${bird.id}`}
      className="group block overflow-hidden rounded-3xl border border-sand bg-white transition hover:-translate-y-0.5 hover:border-sand-deep hover:shadow-[0_18px_40px_-24px_rgba(18,48,31,0.45)]"
    >
      <div className="relative overflow-hidden">
        <BirdImage
          src={bird.image_url}
          alt={bird.common_name}
          className="aspect-[4/3] w-full transition duration-500 group-hover:scale-[1.03]"
        />
        <div className="absolute right-3 top-3">
          <FavouriteButton bird={bird} variant="icon" />
        </div>
      </div>
      <div className="p-5">
        <h3 className="font-display text-lg font-semibold tracking-tight text-forest">{bird.common_name}</h3>
        <p className="font-serif italic text-forest-deep/70">{bird.scientific_name}</p>
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span className="text-xs text-forest-deep/55">{bird.family}</span>
          {bird.conservation_code && <ConservationBadge code={bird.conservation_code} />}
        </div>
      </div>
    </Link>
  );
}
