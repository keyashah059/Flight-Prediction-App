/** A plane seen from the side, facing right, centered on 0,0 so it can sit inside another drawing. */
export function PlaneShape() {
  return (
    <g className="planeShape">
      <path className="tail" d="M-27 -3 L-35 -18 L-27 -18 L-15 -4 Z" />
      <path className="body" d="M-32 -4 H18 C28 -4 34 0 34 3 C34 6 28 8 18 8 H-18 C-26 8 -32 2 -32 -4 Z" />
      <path className="window" d="M20 -1 H27 C29 0 30 1 30.5 2 H20 Z" />
      <path className="windows" d="M-16 0 H14" />
      <path className="wing" d="M4 4 L-14 20 L-22 20 L-10 4 Z" />
    </g>
  );
}

export default function Plane({ className }: { className?: string }) {
  return (
    <svg className={className} viewBox="-38 -22 76 46" aria-hidden="true">
      <PlaneShape />
    </svg>
  );
}
