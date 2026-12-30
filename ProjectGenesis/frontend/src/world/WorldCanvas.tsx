import { Application } from "pixi.js";
import { useEffect, useRef, useState } from "react";

/** Empty PixiJS stage. M4 draws committed world snapshots here. */
export function WorldCanvas() {
  const host = useRef<HTMLDivElement>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const app = new Application();
    let cancelled = false;
    let ready = false;
    app
      .init({ width: 640, height: 360, background: "#1b2027" })
      .then(() => {
        ready = true;
        if (cancelled) app.destroy(true);
        else host.current?.appendChild(app.canvas);
      })
      .catch(() => {
        if (!cancelled) setFailed(true);
      });
    return () => {
      cancelled = true;
      if (ready) app.destroy(true);
    };
  }, []);

  if (failed) return <p role="alert">The canvas renderer could not start.</p>;
  return <div ref={host} aria-label="World view (empty)" role="img" />;
}
