/** Cinematic replay. `?render` waits for the render script; otherwise the page is an interactive viewer. */
import "@fontsource/inter/latin-500.css";
import "@fontsource/inter/latin-600.css";
import "@fontsource/inter/latin-700.css";
import "./viewer.css";
import { useCast } from "./art";
import type { Cut } from "./cut";
import { Replay } from "./replay";
import { Stage } from "./stage";
import { thumbnailView, viewAt } from "./view";
import { startViewer } from "./viewer";

async function load<T>(name: string): Promise<T> {
  const response = await fetch(`/replay-data/${name}`);
  if (!response.ok) throw new Error(`${name} is missing (HTTP ${response.status}). Run python -m cinema.produce first.`);
  return response.json();
}

async function main() {
  const host = document.getElementById("stage")!;
  const [bundle, cut] = await Promise.all([load<Replay["bundle"]>("replay.json"), load<Cut>("cut.json")]);
  useCast(cut.cast_colours);
  const stage = new Stage(new Replay(bundle), cut.width, cut.height, cut.hud);
  await stage.start(host);
  if (!new URLSearchParams(location.search).has("render")) return startViewer(stage, cut);
  document.body.classList.add("render");
  const png = () =>
    new Promise<string>((done) =>
      stage.app.canvas.toBlob!((blob) => {
        const reader = new FileReader();
        reader.onload = () => done((reader.result as string).split(",")[1]);
        reader.readAsDataURL(blob!);
      }, "image/png"),
    );
  Object.assign(window, {
    cinema: {
      frames: cut.frames,
      ticks: bundle.last_tick,
      frame: async (i: number) => {
        stage.draw(viewAt(stage.replay, cut, i / cut.fps));
        return { probe: stage.probe(false), png: await png() };
      },
      state: (tick: number) => {
        stage.draw({ ...viewAt(stage.replay, cut, 0), time: tick });
        return stage.probe(true);
      },
      thumbnail: async () => {
        stage.draw(thumbnailView(stage.replay, cut));
        return { probe: stage.probe(false), png: await png() };
      },
    },
  });
}

main().catch((error) => {
  document.getElementById("message")!.textContent = String(error);
  throw error;
});
