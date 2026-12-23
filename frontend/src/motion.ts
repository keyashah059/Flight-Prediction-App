import { useEffect, useState } from "react";

export const prefersStill = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Counts up from 0 to the target, or jumps straight there if the visitor prefers less motion. */
export function useCountUp(target: number, duration = 1100) {
  const [value, setValue] = useState(() => (prefersStill() ? target : 0));
  useEffect(() => {
    if (prefersStill()) return setValue(target);
    let frame = 0;
    const start = performance.now();
    const tick = (now: number) => {
      const t = Math.min(1, Math.max(0, now - start) / duration);
      setValue(target * (1 - (1 - t) ** 3));
      if (t < 1) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    // Browsers pause animation frames in hidden tabs, so make sure the real number always arrives.
    const finish = setTimeout(() => {
      cancelAnimationFrame(frame);
      setValue(target);
    }, duration + 200);
    return () => {
      cancelAnimationFrame(frame);
      clearTimeout(finish);
    };
  }, [target, duration]);
  return value;
}
