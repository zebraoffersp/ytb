/** The cut made by backend/cinema/cut.py. This file only looks values up and interpolates between them. */

export type Target = { npc?: string; tile?: [number, number] };
type Span = { from: number; to: number };
export type ChartSpec = Span & { fields: string[]; from_tick: number; to_tick: number; title: string };
/** Large values in the corner. `tiles`: two springs to compare, seen from where the followed resident stood after `tick`. */
export type PanelSpec = Span & { kind: "compare" | "collapses" | "springs" | "totals"; rows?: number[]; // rows: second at which each value is spoken
  tiles?: [number, number][]; tick?: number; second_from?: number };
/** A chart of figures that backend/story/worlds.py worked out; the keys of `policies` and `worlds` are names of rules and of worlds of the cut. */
export type StudyChart =
  | { kind: "seeds"; policies: Record<string, string>; seeds: number[]; rows: number[][]; medians: number[]; population: number }
  | { kind: "trips"; policies: Record<string, string>; shares: Record<"started_to_little" | "changed_before_empty", Record<string, number>>; little: number }
  | { kind: "sides"; worlds: string[]; only_first: number; only_second: number; both: number; population: number }
  | { kind: "table"; worlds: string[]; only_first: number; only_second: number; both: number; population: number }
  | { kind: "medians"; policies: Record<string, string>; seeds: number[]; medians: number[]; lower_on: number[]; population: number }
  | { kind: "share"; policies: Record<string, string>; seeds: number[]; measure: "started_to_little" | "changed_before_empty"; shares: Record<string, number>; little: number }
  | { kind: "newly"; policies: Record<string, string>; seeds: number[]; newly: number[]; median: number }
  | { kind: "totals"; worlds: string[]; counts: number[]; population: number }
  | { kind: "score"; world: string; npc: string; tick: number; tiles: number[]; water: number[]; steps: number[]; others?: number[]; step_cost: number; crowd_cost: number; scores: number[] };
/** Charts on a neutral ground: figures of many islands, or of two worlds, that must not be read as belonging to the island behind them. */
export const FILLS = ["medians", "share", "newly", "table"];
export type StudySpec = Span & { rows: number[]; chart: StudyChart };
type Picture = { time: number; camera: [Target, number]; text: string; tile: number; world?: string; hero?: string };
export type Scene = {
  scene: number;
  start: number;
  end: number;
  time: [number, number][];
  camera: [number, Target, number][];
  names: string[];
  springs: (Span & { tile: [number, number]; label: string; gauge?: boolean; beside?: boolean; big?: boolean })[];
  goal: boolean;
  gift: number | null;
  chart: ChartSpec | null;
  abilities: Span | null;
  water_left: (Span & { near_from: number; steps: number }) | null;
  chip: (Span & { text: string }) | null;
  light_hour: number | null;
  fade_out: number;
  // Present only in cuts that use them (pilot V2)
  heatmap?: Span;
  trail?: number; // tick from which the walked route is drawn
  focus?: Span;
  collapses?: Span & { stocked_from: number };
  panel?: PanelSpec;
  // HUD "contextual": what this scene needs, and nothing else
  show?: ("clock" | "status" | "timeline")[];
  status?: string[]; // needs listed on the card of the followed resident
  names_from?: Record<string, number>;
  names_to?: Record<string, number>;
  name_below?: Record<string, number>; // from this second the name is written under the feet, where it hides nobody
  vitals?: Span; // health of the followed resident in large type instead of the name tag
  // Present only in cuts of several runs (ADR 0015): one scene, one world
  world?: string;
  hero?: string;
  banner_to?: number | null; // until then the name of a world that was just entered is large
  dip_in?: number;
  dip_out?: number;
  study?: StudySpec;
};
/** A stored run and what the picture calls it. */
export type WorldSpec = { run_id: string; label: string; policy_label: string; replay: string };
export type Cut = {
  hero: string;
  fps: number;
  width: number;
  height: number;
  hud?: "large" | "contextual"; // sizes for a phone
  outro?: Span & { texts: string[] };
  cast_colours?: Record<string, string>; // "#rrggbb"; without it the cast of the series is meant
  seconds: number;
  frames: number;
  scenes: Scene[];
  subtitles: { from: number; to: number; lines: string[] }[];
  thumbnail: Picture;
  thumbnail_candidates?: Picture[];
  worlds?: Record<string, WorldSpec>;
};

export const smooth = (u: number) => u * u * (3 - 2 * u);
export const clamp01 = (u: number) => Math.min(1, Math.max(0, u));

/** 0 outside a span, 1 inside it, with short fades that stay within it. */
export function shown(span: Span, seconds: number, fade = 0.25): number {
  return clamp01(Math.min((seconds - span.from) / fade + 0.0001, (span.to - seconds) / fade));
}

export function sceneAt(cut: Cut, seconds: number): Scene {
  return cut.scenes.find((s) => seconds < s.end) ?? cut.scenes[cut.scenes.length - 1];
}

export function simTime(scene: Scene, seconds: number): number {
  const keys = scene.time;
  for (let i = 1; i < keys.length; i++) {
    const [a, from] = keys[i - 1];
    const [b, to] = keys[i];
    if (seconds <= b) return from + (to - from) * clamp01((seconds - a) / (b - a));
  }
  return keys[keys.length - 1][1];
}

/** Simulated hours per second of video. */
export function speed(scene: Scene, seconds: number): number {
  return (simTime(scene, seconds + 0.05) - simTime(scene, seconds - 0.05)) / 0.1;
}
