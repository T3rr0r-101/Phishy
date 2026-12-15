import { useState, useEffect } from "react";

// Animates a number from 0 up to `target` over `duration` ms.
// A custom hook is just a function that uses other hooks.
export default function useCountUp(target, duration = 900) {
  const [value, setValue] = useState(0);

  useEffect(() => {
    let frame;
    const start = performance.now();

    const tick = (now) => {
      const t = Math.min(1, (now - start) / duration); // progress 0 → 1
      const eased = 1 - Math.pow(1 - t, 3);            // ease-out: fast then slow
      setValue(Math.round(target * eased));
      if (t < 1) frame = requestAnimationFrame(tick);
    };

    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame); // cleanup if target changes/unmounts
  }, [target, duration]);

  return value;
}