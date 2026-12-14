import { Feather } from "lucide-react";
import { useState } from "react";
import { resolveImageUrl } from "../../api/client";

interface BirdImageProps {
  src?: string | null;
  alt: string;
  className?: string;
  /** Shown on the placeholder when there is no photo. */
  label?: string;
}

/**
 * A bird photo, or a calm illustrated placeholder when no licensed photo
 * is available yet (or the image fails to load).
 */
export function BirdImage({ src, alt, className = "", label }: BirdImageProps) {
  const [failed, setFailed] = useState(false);
  const url = resolveImageUrl(src);

  if (url && !failed) {
    return <img src={url} alt={alt} loading="lazy" onError={() => setFailed(true)} className={`object-cover ${className}`} />;
  }

  return (
    <div
      role="img"
      aria-label={`${alt} (no photo available)`}
      className={`bg-contours relative flex flex-col items-center justify-center gap-2 bg-sand text-forest/70 ${className}`}
    >
      <Feather className="size-10" strokeWidth={1.5} aria-hidden />
      {label && <span className="px-4 text-center font-serif text-sm italic">{label}</span>}
    </div>
  );
}
