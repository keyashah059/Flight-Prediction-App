import { prefersStill } from "../motion";
import type { Risk } from "../trip";
import { PlaneShape } from "./Plane";

const DIRECT = "M60 128 C150 20 390 20 480 128";
// Flights likely to be late circle once before landing, like a real holding pattern.
const HOLDING = "M60 128 C120 56 220 40 300 48 C366 54 372 104 326 104 C280 104 286 54 350 52 C410 50 450 92 480 128";

/** The plane takes off, crosses the sky and lands. Give it a new key to fly it again. */
export default function FlightPath({ origin, dest, risk }: { origin: string; dest: string; risk: Risk }) {
  const path = risk === "high" ? HOLDING : DIRECT;
  const seconds = risk === "high" ? "3.6s" : "2.4s";
  return (
    <svg className="route" viewBox="0 0 540 168" role="img" aria-label={`Flight path from ${origin} to ${dest}`}>
      <path className="trail" d={path} />
      <path className="runway" d="M22 142 H98 M442 142 H518" />
      <text x="60" y="163">{origin}</text>
      <text x="480" y="163">{dest}</text>
      {prefersStill() ? (
        <g transform="translate(480 122)"><PlaneShape /></g>
      ) : (
        <g>
          <g>
            <PlaneShape />
            {/* Level out on touchdown */}
            <animateTransform attributeName="transform" type="rotate" values="0;0;-50" keyTimes="0;0.86;1"
              dur={seconds} fill="freeze" />
          </g>
          <animateMotion path={path} dur={seconds} rotate="auto" fill="freeze" calcMode="spline"
            keyTimes="0;1" keySplines="0.4 0 0.3 1" keyPoints="0;1" />
        </g>
      )}
    </svg>
  );
}
