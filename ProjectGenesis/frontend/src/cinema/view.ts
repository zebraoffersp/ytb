/** One moment to draw. The cut and the interactive viewer both produce this, so both use the same drawing code. */
import { iso } from "./art";
import { clamp01, FILLS, sceneAt, shown, simTime, smooth, speed, type ChartSpec, type Cut, type PanelSpec, type Scene, type StudySpec, type Target } from "./cut";
import type { Replay } from "./replay";

export type View = {
  time: number; // simulated hours; an integer is the committed state after that tick
  seconds: number; // drives water and walking motion only
  camera: { x: number; y: number; zoom: number };
  hero: number;
  names: string[];
  springs: { tile: number; label: string; alpha: number; gauge?: boolean; beside?: boolean; big?: boolean }[];
  goal: boolean;
  gift: number | null;
  chart: { spec: ChartSpec; alpha: number } | null;
  abilities: number;
  waterLeft: { alpha: number; near: number; steps: number } | null;
  chip: { text: string; alpha: number } | null;
  subtitle: string[] | null;
  lightHour: number | null;
  speed: number;
  fade: number;
  headline: string | null; // thumbnail only
  heatmap?: number;
  trail?: number;
  focus?: number;
  collapses?: { alpha: number; stocked: number };
  panel?: { spec: PanelSpec; alpha: number; second: boolean; rows: number };
  study?: { spec: StudySpec; alpha: number; rows: number[]; seconds: number }; // rows: seconds since each group of values appeared, below 0 before
  show?: string[];
  below?: string[];
  status?: string[];
  vitals?: number;
  outro?: { alpha: number; texts: string[] };
  world?: string; // which replay is drawn; without it the first one
  banner?: number; // 1 while the name of the world is large, 0 when it has its normal size
  dip?: number;
};

const inside = (span: { from: number; to: number }, seconds: number) => seconds >= span.from && seconds < span.to;

/** What belongs to the first picture of a scene is there in its first frame. */
const atOnce = (scene: Scene, span: { from: number; to: number }) => ({ from: span.from === scene.start ? span.from - 1 : span.from, to: span.to === scene.end ? span.to + 1 : span.to });

const CAMERA_WINDOW = 0.7; // seconds; hides the stop at every hour when following a resident

function point(replay: Replay, target: Target, times: number[]) {
  const parts: [number, number][] = [];
  if (target.tile) parts.push(target.tile);
  if (target.npc) {
    const npc = Number(target.npc.slice(4));
    const places = times.map((t) => replay.place(npc, t));
    parts.push([places.reduce((s, p) => s + p.x, 0) / places.length, places.reduce((s, p) => s + p.y, 0) / places.length]);
  }
  return iso(parts.reduce((s, p) => s + p[0], 0) / parts.length, parts.reduce((s, p) => s + p[1], 0) / parts.length);
}

function cameraAt(replay: Replay, scene: Scene, seconds: number) {
  const times = Array.from({ length: 15 }, (_, i) => {
    const at = seconds + ((i - 7) / 7) * CAMERA_WINDOW;
    return simTime(scene, Math.min(scene.end, Math.max(scene.start, at)));
  });
  const keys = scene.camera;
  const next = Math.max(1, keys.findIndex(([s]) => s >= seconds) === -1 ? keys.length - 1 : keys.findIndex(([s]) => s >= seconds));
  const [a, from, zoomA] = keys[next - 1];
  const [b, to, zoomB] = keys[next];
  const u = smooth(clamp01((seconds - a) / (b - a)));
  const p = point(replay, from, times);
  const q = point(replay, to, times);
  const zoom = Math.exp(Math.log(zoomA) + (Math.log(zoomB) - Math.log(zoomA)) * u);
  // Move the centre in step with the zoom, so the target does not drift out of the frame while the view widens.
  const w = Math.abs(zoomA - zoomB) < 0.01 ? u : (1 / zoom - 1 / zoomA) / (1 / zoomB - 1 / zoomA);
  return { x: p.x + (q.x - p.x) * w, y: p.y + (q.y - p.y) * w, zoom };
}

/** Darkens the last moments of one world and the first of the next. The cut itself is hard: no frame holds two worlds. */
function dipAt(scene: Scene, seconds: number): number {
  const before = scene.dip_in ? 1 - (seconds - scene.start) / scene.dip_in : 0;
  const after = scene.dip_out ? 1 - (scene.end - seconds) / scene.dip_out : 0;
  return smooth(clamp01(Math.max(before, after)));
}

export function viewAt(replay: Replay, cut: Cut, seconds: number): View {
  const scene = sceneAt(cut, seconds);
  const cue = cut.subtitles.find((c) => c.from <= seconds && seconds < c.to);
  const water = scene.water_left;
  return {
    time: simTime(scene, seconds),
    seconds,
    camera: cameraAt(replay, scene, seconds),
    hero: Number((scene.hero ?? cut.hero).slice(4)),
    names: scene.names.filter((n) => seconds >= (scene.names_from?.[n] ?? 0) && seconds < (scene.names_to?.[n] ?? Infinity)),
    springs: scene.springs
      .filter((s) => seconds >= s.from && seconds < s.to)
      .map((s) => ({ tile: s.tile[1] * replay.bundle.size + s.tile[0], label: s.label, alpha: s.big ? shown(atOnce(scene, s), seconds) : clamp01((seconds - s.from) / 0.25 + 0.05), gauge: s.gauge, beside: s.beside, big: s.big })),
    goal: scene.goal,
    gift: scene.gift,
    chart: scene.chart && seconds >= scene.chart.from ? { spec: scene.chart, alpha: clamp01((seconds - scene.chart.from) / 0.3) } : null,
    abilities: scene.abilities ? shown(scene.abilities, seconds) : 0,
    waterLeft: water && seconds >= water.from ? { alpha: clamp01((seconds - water.from) / 1.2), near: clamp01((seconds - water.near_from) / 0.6), steps: water.steps } : null,
    chip: scene.chip && seconds >= scene.chip.from && seconds < scene.chip.to ? { text: scene.chip.text, alpha: clamp01((seconds - scene.chip.from) / 0.2 + 0.05) } : null,
    subtitle: cue?.lines ?? null,
    lightHour: scene.light_hour,
    speed: speed(scene, seconds),
    fade: scene.fade_out ? clamp01((seconds - (scene.end - scene.fade_out)) / scene.fade_out) : 0,
    headline: null,
    heatmap: scene.heatmap && inside(scene.heatmap, seconds) ? shown(scene.heatmap, seconds, 0.6) : undefined,
    trail: scene.trail,
    focus: scene.focus && inside(scene.focus, seconds) ? shown(cut.hud === "contextual" ? atOnce(scene, scene.focus) : scene.focus, seconds, 0.6) : undefined,
    collapses: scene.collapses && inside(scene.collapses, seconds) ? { alpha: shown(scene.collapses, seconds), stocked: clamp01((seconds - scene.collapses.stocked_from) / 0.4) } : undefined,
    panel: scene.panel && inside(scene.panel, seconds) ? { spec: scene.panel, alpha: shown(scene.panel, seconds, 0.3), second: seconds >= (scene.panel.second_from ?? Infinity), rows: scene.panel.rows?.filter((r) => seconds >= r).length ?? Infinity } : undefined,
    study: scene.study && inside(scene.study, seconds) ? { spec: scene.study, alpha: FILLS.includes(scene.study.chart.kind) ? 1 : shown(scene.study, seconds, 0.3), seconds, rows: scene.study.rows.map((r) => seconds - r) } : undefined,
    show: scene.show,
    below: Object.keys(scene.name_below ?? {}).filter((n) => seconds >= scene.name_below![n]),
    status: scene.status,
    vitals: scene.vitals && inside(scene.vitals, seconds) ? shown(atOnce(scene, scene.vitals), seconds) : undefined,
    outro: cut.outro && seconds >= cut.outro.from ? { alpha: clamp01((seconds - cut.outro.from) / 0.6), texts: cut.outro.texts } : undefined,
    ...(scene.world === undefined ? {} : { world: scene.world, banner: scene.banner_to ? 1 - smooth(clamp01((seconds - scene.banner_to + 0.3) / 0.3)) : 0, dip: dipAt(scene, seconds) }),
  };
}

export function thumbnailView(replay: Replay, cut: Cut, shown = cut.thumbnail): View {
  const { time, camera, text, tile, world } = shown;
  return {
    time, seconds: 1.5, camera: { ...point(replay, camera[0], [time]), zoom: camera[1] }, hero: Number((shown.hero ?? cut.hero).slice(4)), names: [], goal: false, gift: null,
    springs: [{ tile, label: "", alpha: 1 }], chart: null, abilities: 0, waterLeft: null, chip: null, subtitle: null, lightHour: 17, speed: 0, fade: 0, headline: text, focus: 0.75, world, // the light around the resident survives a small picture
  };
}
