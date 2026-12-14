import { Heart } from "lucide-react";
import { Link } from "react-router-dom";
import { BirdCard } from "../components/bird/BirdCard";
import { EmptyState, PageHeader } from "../components/States";
import { useFavourites } from "../hooks/useLocalStore";

export function FavouritesPage() {
  const { favourites } = useFavourites();

  return (
    <div className="mx-auto max-w-6xl px-5 pt-12 sm:px-8">
      <PageHeader title="Favourite birds">Species you saved, stored in this browser.</PageHeader>

      {favourites.length === 0 ? (
        <EmptyState
          icon={<Heart className="size-6" />}
          title="No favourites yet"
          action={
            <Link to="/explore" className="rounded-full bg-forest px-6 py-3 font-medium text-paper hover:bg-forest-deep">
              Explore birds
            </Link>
          }
        >
          Tap the heart on any bird to save it here.
        </EmptyState>
      ) : (
        <ul className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {favourites.map((b) => (
            <li key={b.id}>
              <BirdCard bird={b} />
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
