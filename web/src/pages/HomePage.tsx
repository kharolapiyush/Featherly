import { Link } from "react-router-dom";
import { IdentifyExperience } from "../components/identify/IdentifyExperience";

export function HomePage() {
  return (
    <>
      <section className="bg-contours relative">
        {/* soft fade so the contour texture never competes with the dropzone */}
        <div aria-hidden className="absolute inset-0 bg-gradient-to-b from-paper/40 via-paper/70 to-paper" />

        <div className="relative mx-auto max-w-4xl px-5 pb-16 pt-14 sm:px-8 sm:pt-20">
          <h1 className="max-w-3xl font-display text-[2.6rem] font-semibold leading-[1.05] tracking-[-0.03em] text-forest sm:text-6xl md:text-[4.25rem]">
            Discover the bird behind every feather.
          </h1>
          <p className="mt-5 max-w-2xl font-serif text-xl leading-relaxed text-forest-deep/80 sm:text-[1.4rem]">
            Upload a photograph and let AI uncover its identity, origin, scientific name and story.
          </p>

          <div className="mt-10">
            <IdentifyExperience />
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-4xl px-5 sm:px-8">
        <div className="grid gap-8 rounded-[28px] bg-sand/60 p-8 sm:grid-cols-[1fr_auto] sm:items-center">
          <div>
            <h2 className="font-display text-2xl font-semibold tracking-tight text-forest">Tips for a good identification</h2>
            <ul className="mt-3 space-y-1.5 text-forest-deep/80">
              <li>Keep the whole bird in frame and in focus.</li>
              <li>Crop out most of the background if the bird is small.</li>
              <li>One bird per photo works best.</li>
            </ul>
          </div>
          <Link
            to="/explore"
            className="justify-self-start rounded-full border border-forest/30 px-6 py-3 font-medium text-forest transition hover:bg-forest hover:text-paper sm:justify-self-end"
          >
            Browse all species
          </Link>
        </div>
      </section>
    </>
  );
}
