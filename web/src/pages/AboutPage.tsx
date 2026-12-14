import { Link } from "react-router-dom";
import { PageHeader } from "../components/States";

// This really is a sequence, so the steps are numbered.
const STEPS = [
  {
    title: "You upload a photo",
    text: "The browser checks the file type and size, then sends the image to the Avestra server.",
  },
  {
    title: "The image is prepared",
    text: "The server resizes the photo to the size the model was trained on, 224 by 224 pixels.",
  },
  {
    title: "The model scores every species",
    text: "A convolutional neural network (EfficientNetB0, adapted with transfer learning) outputs a probability for each species it knows.",
  },
  {
    title: "Low-confidence answers are flagged",
    text: "If no species scores high enough, Avestra says it isn't sure instead of guessing.",
  },
  {
    title: "Facts come from the database",
    text: "The top species is looked up in a PostgreSQL database of names, taxonomy, ranges and conservation status.",
  },
];

export function AboutPage() {
  return (
    <div className="mx-auto max-w-3xl px-5 pt-12 sm:px-8">
      <PageHeader title="About Avestra">
        Avestra helps people put a name to the birds they photograph, and learn where each species comes from and how
        it lives.
      </PageHeader>

      <section aria-labelledby="how">
        <h2 id="how" className="font-display text-2xl font-semibold tracking-tight text-forest">How identification works</h2>
        <ol className="mt-6 space-y-6">
          {STEPS.map((s, i) => (
            <li key={s.title} className="flex gap-5">
              <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-forest font-display font-semibold text-paper">
                {i + 1}
              </span>
              <div>
                <h3 className="font-semibold text-forest">{s.title}</h3>
                <p className="mt-1 font-serif text-lg leading-relaxed text-forest-deep/80">{s.text}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <section aria-labelledby="limits" className="mt-14 rounded-[28px] bg-sand/60 p-8">
        <h2 id="limits" className="font-display text-2xl font-semibold tracking-tight text-forest">What it can't do</h2>
        <ul className="mt-4 space-y-2 font-serif text-lg leading-relaxed text-forest-deep/80">
          <li>It only knows the species it was trained on. A bird outside that list will be reported as unknown or mismatched.</li>
          <li>Blurry, distant or partly hidden birds are often misidentified.</li>
          <li>Confidence is the model's own estimate, not a guarantee. Check rare or important sightings with experts.</li>
        </ul>
      </section>

      <div className="mt-12">
        <Link to="/" className="rounded-full bg-forest px-7 py-3.5 font-medium text-paper hover:bg-forest-deep">
          Identify a bird
        </Link>
      </div>
    </div>
  );
}
