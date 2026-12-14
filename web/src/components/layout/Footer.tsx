import { Code, Mail } from "lucide-react";
import { Link } from "react-router-dom";
import { config } from "../../config";
import { Logo } from "./Logo";

export function Footer() {
  return (
    <footer className="mt-24 border-t border-sand bg-sand/40">
      <div className="mx-auto grid max-w-6xl gap-10 px-5 py-12 sm:px-8 md:grid-cols-[1.4fr_1fr_1fr]">
        <div>
          <Logo />
          <p className="mt-4 max-w-sm text-sm leading-relaxed text-forest-deep/75">
            A student project that identifies bird species from photographs and shows their names, origin and range.
            Predictions can be wrong; check important identifications with a field guide or local birders.
          </p>
        </div>

        <nav aria-label="Footer">
          <h2 className="text-sm font-semibold text-forest">Pages</h2>
          <ul className="mt-3 space-y-2 text-sm text-forest-deep/80">
            <li><Link className="hover:text-forest hover:underline" to="/">Identify a bird</Link></li>
            <li><Link className="hover:text-forest hover:underline" to="/explore">Explore birds</Link></li>
            <li><Link className="hover:text-forest hover:underline" to="/history">Recent identifications</Link></li>
            <li><Link className="hover:text-forest hover:underline" to="/favourites">Favourite birds</Link></li>
            <li><Link className="hover:text-forest hover:underline" to="/about">About Avestra</Link></li>
          </ul>
        </nav>

        <div>
          <h2 className="text-sm font-semibold text-forest">Project</h2>
          <ul className="mt-3 space-y-2 text-sm text-forest-deep/80">
            {config.githubUrl && (
              <li>
                <a className="inline-flex items-center gap-2 hover:text-forest hover:underline" href={config.githubUrl} target="_blank" rel="noreferrer">
                  <Code className="size-4" aria-hidden /> Source code on GitHub
                </a>
              </li>
            )}
            {config.contactEmail && (
              <li>
                <a className="inline-flex items-center gap-2 hover:text-forest hover:underline" href={`mailto:${config.contactEmail}`}>
                  <Mail className="size-4" aria-hidden /> {config.contactEmail}
                </a>
              </li>
            )}
            <li>Built with React, FastAPI, PostgreSQL and TensorFlow.</li>
          </ul>
        </div>
      </div>
      <p className="border-t border-sand py-5 text-center text-xs text-forest-deep/55">
        © {new Date().getFullYear()} Avestra AI. Educational project.
      </p>
    </footer>
  );
}
