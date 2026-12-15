import { ArrowLeft, Globe2, Leaf, MapPinned, Plane, Ruler, Utensils } from "lucide-react";
import type { ReactNode } from "react";
import { Link, useParams } from "react-router-dom";
import { getBird } from "../api/birds";
import { AtAGlance } from "../components/bird/AtAGlance";
import { BirdImage } from "../components/bird/BirdImage";
import { ConservationBadge } from "../components/bird/ConservationBadge";
import { FavouriteButton } from "../components/bird/FavouriteButton";
import { DemoNotice } from "../components/DemoNotice";
import { ErrorState, LoadingState } from "../components/States";
import { config } from "../config";
import { useAsync } from "../hooks/useAsync";
import { getSessionPhoto } from "../lib/sessionPhoto";

function Fact({ icon, title, children }: { icon: ReactNode; title: string; children: ReactNode }) {
  return (
    <div className="flex gap-4">
      <div className="mt-0.5 flex size-10 shrink-0 items-center justify-center rounded-full bg-sand text-forest">{icon}</div>
      <div>
        <h3 className="font-semibold text-forest">{title}</h3>
        <p className="mt-1 font-serif text-[1.08rem] leading-relaxed text-forest-deep/85">{children}</p>
      </div>
    </div>
  );
}

export function BirdPage() {
  const { id } = useParams();
  const birdId = Number(id);
  const valid = Number.isInteger(birdId) && birdId > 0;
  const { data: bird, error, loading, retry } = useAsync(
    (signal) => (valid ? getBird(birdId, signal) : Promise.reject(new Error("invalid"))),
    [birdId],
  );

  if (!valid) return <ErrorState title="Bird not found" message="This link doesn't point to a bird profile." />;
  if (loading) return <LoadingState label="Loading bird profile" />;
  if (error || !bird) return <ErrorState title="Couldn't load this bird" message={error ?? "Unknown error"} onRetry={retry} />;

  const userPhoto = getSessionPhoto(bird.id);
  const ranges = [
    { title: "Native range", text: bird.native_range },
    { title: "Introduced range", text: bird.introduced_range },
    { title: "Current distribution", text: bird.distribution },
  ].filter((r) => r.text);

  return (
    <article className="mx-auto max-w-6xl px-5 pb-8 pt-8 sm:px-8">
      <Link to="/explore" className="inline-flex items-center gap-2 rounded-full px-3 py-1.5 text-sm font-medium text-forest-deep/75 hover:bg-sand">
        <ArrowLeft className="size-4" aria-hidden /> All birds
      </Link>

      {config.demoMode && (
        <div className="mt-4">
          <DemoNotice>This profile is sample text for UI development. It will be replaced by verified records from the database.</DemoNotice>
        </div>
      )}

      {/* Hero: photo + names */}
      <header className="mt-6 grid gap-8 lg:grid-cols-[1.15fr_1fr] lg:items-end">
        <div className="relative overflow-hidden rounded-[28px]">
          {userPhoto ? (
            <img src={userPhoto} alt={`Your photo, identified as ${bird.common_name}`} className="aspect-[4/3] w-full bg-forest-deep object-contain" />
          ) : (
            <BirdImage src={bird.image_url} alt={bird.common_name} label={bird.scientific_name} className="aspect-[4/3] w-full" />
          )}
          {userPhoto && <span className="absolute left-4 top-4 rounded-full bg-paper/90 px-3 py-1 text-xs font-medium text-forest">Your photo</span>}
          {!userPhoto && bird.image_credit && (
            <span className="absolute bottom-3 right-3 rounded-full bg-black/50 px-2.5 py-1 text-[11px] text-white">{bird.image_credit}</span>
          )}
        </div>

        <div className="pb-2">
          <p className="text-sm font-medium text-moss">
            {[bird.order, bird.family].filter(Boolean).join(" / ")}
          </p>
          <h1 className="mt-2 font-display text-5xl font-semibold leading-[1.02] tracking-[-0.03em] text-forest sm:text-6xl">{bird.common_name}</h1>
          <p className="mt-2 font-serif text-3xl italic text-forest-deep/80">{bird.scientific_name}</p>

          {bird.native_names.length > 0 && (
            <ul className="mt-6 flex flex-wrap gap-2" aria-label="Local names">
              {bird.native_names.map((n) => (
                <li key={`${n.language}-${n.name}`} className="rounded-2xl border border-sand-deep bg-white px-3.5 py-2">
                  <span className="font-medium text-forest-deep">{n.name}</span>
                  {n.script_name && <span lang="und" className="ml-1.5 text-forest-deep/70">{n.script_name}</span>}
                  <span className="ml-2 text-xs text-forest-deep/55">
                    {n.language}
                    {n.region ? `, ${n.region}` : ""}
                  </span>
                </li>
              ))}
            </ul>
          )}

          <div className="mt-6 flex flex-wrap items-center gap-3">
            {bird.conservation_status && <ConservationBadge code={bird.conservation_status.code} size="md" />}
            <FavouriteButton bird={bird} />
          </div>
        </div>
      </header>

      {bird.description && (
        <p className="mt-12 max-w-3xl font-serif text-2xl leading-relaxed text-forest-deep/90">{bird.description}</p>
      )}

      <section aria-labelledby="glance" className="mt-10 rounded-[28px] bg-sand/50 p-4 sm:p-5">
        <h2 id="glance" className="sr-only">At a glance</h2>
        <AtAGlance bird={bird} showRange={false} />
      </section>

      <div className="mt-12 grid gap-12 lg:grid-cols-[1fr_1fr]">
        {/* Natural history */}
        <section aria-labelledby="nh" className="space-y-7" hidden={!(bird.habitat || bird.diet || bird.physical_characteristics || bird.migration)}>
          <h2 id="nh" className="font-display text-2xl font-semibold tracking-tight text-forest">Natural history</h2>
          {bird.habitat && <Fact icon={<Leaf className="size-5" />} title="Habitat">{bird.habitat}</Fact>}
          {bird.diet && <Fact icon={<Utensils className="size-5" />} title="Diet">{bird.diet}</Fact>}
          {bird.physical_characteristics && <Fact icon={<Ruler className="size-5" />} title="Appearance">{bird.physical_characteristics}</Fact>}
          {bird.migration && <Fact icon={<Plane className="size-5" />} title="Migration">{bird.migration}</Fact>}
        </section>

        {/* Geography */}
        <section aria-labelledby="geo" className="space-y-7">
          <h2 id="geo" className="font-display text-2xl font-semibold tracking-tight text-forest">Where it lives</h2>
          {bird.origin && <Fact icon={<Globe2 className="size-5" />} title="Geographic origin">{bird.origin}</Fact>}
          {ranges.map((r) => (
            <Fact key={r.title} icon={<MapPinned className="size-5" />} title={r.title}>{r.text}</Fact>
          ))}
          {ranges.length === 0 && !bird.origin && (
            <p className="rounded-2xl bg-sky/40 px-4 py-3 text-sm text-forest-deep/75">
              No verified range information for this species yet.
            </p>
          )}
        </section>
      </div>

      {bird.facts.length > 0 && (
        <section aria-labelledby="facts" className="mt-14 rounded-[28px] bg-forest px-7 py-9 text-paper sm:px-10">
          <h2 id="facts" className="font-display text-2xl font-semibold tracking-tight">Worth knowing</h2>
          <ul className="mt-5 space-y-3 font-serif text-lg leading-relaxed text-paper/90">
            {bird.facts.map((f) => (
              <li key={f} className="flex gap-3">
                <span aria-hidden className="mt-3 size-1.5 shrink-0 rounded-full bg-sky" />
                {f}
              </li>
            ))}
          </ul>
        </section>
      )}

      {bird.sources.length > 0 && (
        <section aria-labelledby="src" className="mt-10">
          <h2 id="src" className="text-sm font-semibold text-forest">Sources</h2>
          <ul className="mt-2 space-y-1 text-sm text-forest-deep/70">
            {bird.sources.map((s) => (
              <li key={s.name}>
                {s.url ? (
                  <a href={s.url} target="_blank" rel="noreferrer" className="text-sky-deep underline-offset-2 hover:underline">{s.name}</a>
                ) : (
                  s.name
                )}
              </li>
            ))}
          </ul>
        </section>
      )}
    </article>
  );
}
