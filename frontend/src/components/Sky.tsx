import Plane from "./Plane";

function Cloud({ className }: { className: string }) {
  return (
    <svg className={`cloud ${className}`} viewBox="0 0 200 80">
      <path d="M30 74 C8 74 4 48 26 44 C24 22 54 14 66 30 C76 4 118 4 124 32 C142 18 168 30 162 48 C190 48 190 74 168 74 Z" />
    </svg>
  );
}

/** The moving backdrop: drifting clouds and planes crossing. Decoration only. */
export default function Sky() {
  return (
    <div className="sky" aria-hidden="true">
      <Cloud className="c1" />
      <Cloud className="c2" />
      <Cloud className="c3" />
      <Cloud className="c4" />
      <div className="flyer f1"><Plane /></div>
      <div className="flyer f2"><Plane /></div>
    </div>
  );
}
