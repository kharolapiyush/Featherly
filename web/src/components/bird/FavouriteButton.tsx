import { Heart } from "lucide-react";
import { useFavourites } from "../../hooks/useLocalStore";
import type { BirdSummary } from "../../types/bird";

export function FavouriteButton({ bird, variant = "pill" }: { bird: BirdSummary; variant?: "pill" | "icon" }) {
  const { isFavourite, toggle } = useFavourites();
  const saved = isFavourite(bird.id);
  const label = saved ? `Remove ${bird.common_name} from favourites` : `Save ${bird.common_name} to favourites`;

  if (variant === "icon") {
    return (
      <button
        type="button"
        aria-label={label}
        aria-pressed={saved}
        onClick={(e) => {
          e.preventDefault(); // cards are links; don't navigate
          e.stopPropagation();
          toggle(bird);
        }}
        className="flex size-10 items-center justify-center rounded-full bg-paper/90 text-forest shadow-sm backdrop-blur transition hover:scale-105"
      >
        <Heart className={`size-5 transition ${saved ? "fill-danger text-danger" : ""}`} aria-hidden />
      </button>
    );
  }

  return (
    <button
      type="button"
      aria-pressed={saved}
      onClick={() => toggle(bird)}
      className={`inline-flex items-center gap-2 rounded-full border px-4 py-2 text-sm font-medium transition ${
        saved ? "border-danger/30 bg-danger/10 text-danger" : "border-sand-deep bg-white text-forest hover:border-forest/40"
      }`}
    >
      <Heart className={`size-4 ${saved ? "fill-danger" : ""}`} aria-hidden />
      {saved ? "Saved to favourites" : "Save to favourites"}
    </button>
  );
}
