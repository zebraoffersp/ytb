/** Cinematic replay. `?render` waits for the render script; otherwise the page is an interactive viewer. */
import "@fontsource/inter/latin-500.css";
import "@fontsource/inter/latin-600.css";
import "@fontsource/inter/latin-700.css";
import "./viewer.css";
import { useCast } from "./art";
import { sceneAt, type Cut } from "./cut";
import { Replay } from "./replay";
import { Stage } from "./stage";
import { startViewer } from "./viewer";

async function load<T>(name: string): Promise<T> {
  const response = await fetch(`/replay-data/${name}`);
  if (!response.ok) throw new Error(`${name} is missing (HTTP ${response.status}). Run python -m cinema.produce first.`);
  return response.json();
}

async function main() {
  const host = document.getElementById("stage")!;
  const cut = await load<Cut>("cut.json");
  const replay = async (name: string) => new Replay(await load<Replay["bundle"]>(name));
  const { worlds } = cut;
  const source = worlds
    ? Object.fromEntries(await Promise.all(Object.entries(worlds).map(async ([key, w]) => [key, { replay: await replay(w.replay), name: `${w.label} · ${w.policy_label}`, label: w.label, policy: w.policy_label }] as const)))
    : await replay("replay.json");
  useCast(cut.cast_colours);
  const stage = new Stage(source, cut.width, cut.height, cut.hud);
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
      ticks: stage.replay.bundle.last_tick,
      worlds: worlds ? Object.keys(worlds) : null,
      frame: async (i: number) => {
        stage.draw(stage.viewAt(cut, i / cut.fps));
        // Right after a change of world everyone and every tile is reported, to show that nothing stayed behind
        const enters = !!worlds && (i === 0 || sceneAt(cut, i / cut.fps) !== sceneAt(cut, (i - 1) / cut.fps));
        return { probe: stage.probe(enters), png: await png() };
      },
      state: (tick: number, world?: string) => {
        stage.draw({ ...stage.viewAt(cut, 0), time: tick, ...(world === undefined ? {} : { world }) });
        return stage.probe(true);
      },
      candidates: cut.thumbnail_candidates?.length ?? 0,
      thumbnail: async (candidate?: number) => {
        stage.draw(stage.thumbnail(cut, candidate));
        return { probe: stage.probe(false), png: await png() };
      },
    },
  });
}

main().catch((error) => {
  document.getElementById("message")!.textContent = String(error);
  throw error;
});
