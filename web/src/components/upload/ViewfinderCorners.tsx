/**
 * Four camera-viewfinder brackets. `active` pulls them inward, like a
 * camera locking focus: used for drag-over and while the model runs.
 */
export function ViewfinderCorners({ active, light = false }: { active: boolean; light?: boolean }) {
  const inset = active ? "18px" : "28px";
  const color = light ? "border-white/90" : active ? "border-sky-deep" : "border-forest/70";
  const base = `pointer-events-none absolute size-9 transition-all duration-300 ease-out ${color}`;

  return (
    <div aria-hidden className="pointer-events-none absolute inset-0">
      <span className={`${base} rounded-tl-xl border-t-[3px] border-l-[3px]`} style={{ top: inset, left: inset }} />
      <span className={`${base} rounded-tr-xl border-t-[3px] border-r-[3px]`} style={{ top: inset, right: inset }} />
      <span className={`${base} rounded-bl-xl border-b-[3px] border-l-[3px]`} style={{ bottom: inset, left: inset }} />
      <span className={`${base} rounded-br-xl border-b-[3px] border-r-[3px]`} style={{ bottom: inset, right: inset }} />
    </div>
  );
}
