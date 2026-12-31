/** Charts of the experiment. Every value comes from the storyboard; nothing is worked out here but where it is drawn. */
import { Container, Graphics, Text } from "pixi.js";
import type { StudyChart, StudySpec } from "./cut";

const PANEL = 0x101820;
const INK = 0xf3f6f8;
const SOFT = 0xb4c0ca;
const TRACK = 0x33424f;
/** One colour per world, in the order of the cut. Checked together for colour-blind separation and contrast on the panel colour. */
const WORLDS = [0xc98500, 0x3987e5, 0xd55181];
const NEUTRAL = 0x93a1ad;
/** Name of every world by its key, in the order of the cut. */
export type Worlds = Record<string, string>;
export const worldColour = (worlds: Worlds, key: string) => WORLDS[Object.keys(worlds).indexOf(key)] ?? NEUTRAL;

/** The box in the picture of 1920 x 1080: under the notice and the world tag, above two lines of subtitles. */
const BOX = { x: 640, y: 186, w: 1240, h: 624 };
const HALF = { trips: 270, sides: 216 };
/** backend/cinema/study.py holds the same numbers and compares them with what is reported. */
export const PLOT = { dots: 600, bars: 760, cell: 27, step: 32 };

/** What is on screen, for the check against the experiment. Marks are [world, place in the chart, pixels]. */
export type StudyShown = { kind: string; texts: string[]; marks: [string, number, number][]; colours: Record<string, string>; box: number[] };

const ease = (u: number) => 1 - (1 - Math.min(1, Math.max(0, u))) ** 3;
const hex = (c: number) => `#${c.toString(16).padStart(6, "0")}`;
export const percent = (v: number) => (v > 0 && v < 1 ? "<1%" : `${Math.round(v)}%`);

export class StudyChartBox extends Container {
  private readonly art = new Graphics();
  private readonly texts: Text[] = [];
  private used = 0;

  constructor(private readonly worlds: Worlds) {
    super();
    this.position.set(BOX.x, BOX.y);
    this.addChild(this.art);
  }

  private write(value: string, x: number, y: number, size: number, ink = INK, anchor = 0, weight: "500" | "600" | "700" = "500", alpha = 1): Text {
    if (this.texts.length <= this.used) {
      const t = new Text({ text: "", style: { fontFamily: "Inter", fontSize: size } });
      this.texts.push(t);
      this.addChild(t);
    }
    const t = this.texts[this.used++];
    if (t.text !== value) t.text = value;
    if (t.style.fontSize !== size) t.style.fontSize = size;
    if (t.style.fontWeight !== weight) t.style.fontWeight = weight;
    t.style.fill = ink;
    t.anchor.set(anchor, 0.5);
    t.position.set(x, y);
    t.alpha = alpha;
    t.visible = true;
    return t;
  }

  draw(view: { spec: StudySpec; alpha: number; rows: number[] } | undefined): StudyShown | null {
    this.visible = !!view;
    if (!view) return null;
    this.alpha = view.alpha;
    this.used = 0;
    this.texts.forEach((t) => (t.visible = false));
    const { chart } = view.spec;
    // The box is only as high as what it shows, so that the island stays visible until the second group comes
    const h = chart.kind === "seeds" ? BOX.h : HALF[chart.kind] + (BOX.h - HALF[chart.kind]) * ease((view.rows[1] + 0.35) / 0.35);
    this.art.clear().roundRect(0, 0, BOX.w, h, 20).fill({ color: PANEL, alpha: 0.93 });
    const marks = chart.kind === "seeds" ? this.seeds(chart, view.rows) : chart.kind === "trips" ? this.trips(chart, view.rows) : this.sides(chart, view.rows);
    const keys = chart.kind === "sides" ? chart.worlds : Object.values(chart.policies);
    return { kind: chart.kind, texts: this.texts.filter((t) => t.visible).map((t) => t.text), marks, colours: Object.fromEntries(keys.map((k) => [k, hex(worldColour(this.worlds, k))])), box: [BOX.x, BOX.y, BOX.x + BOX.w, BOX.y + Math.round(h)] };
  }

  /** One row per island, one dot per rule, all on one axis from zero; the medians in large type beside it. */
  private seeds(chart: Extract<StudyChart, { kind: "seeds" }>, since: number[]): StudyShown["marks"] {
    const [px, top, bottom] = [570, 116, 490];
    const most = 20 * Math.ceil(Math.max(...chart.rows.flat()) / 20);
    const X = (v: number) => (PLOT.dots * v) / most;
    const step = (bottom - top) / (chart.rows.length - 1);
    const g = this.art;
    this.write(`Median of ${chart.seeds.length} islands`, 44, 48, 32, SOFT);
    this.write("Residents who collapse, on each island", px, 48, 32, SOFT);
    for (let v = 0; v <= most; v += 20) {
      g.rect(px + X(v) - 1, top - 22, 2, bottom - top + 44).fill(TRACK);
      this.write(String(v), px + X(v), bottom + 46, 28, SOFT, 0.5);
    }
    chart.seeds.forEach((_, i) => g.rect(px, top + i * step - 1, PLOT.dots, 2).fill({ color: TRACK, alpha: 0.5 }));
    const marks: StudyShown["marks"] = [];
    Object.values(chart.policies).forEach((world, k) => {
      const color = worldColour(this.worlds, world);
      const y = 142 + k * 164;
      const seen = ease(since[k] / 0.4);
      // Which rule has which colour is there from the start; its number comes when it is spoken
      g.circle(64, y, 16).fill(color);
      this.write(`${this.worlds[world]}'s rule`, 270, y + 4, 32, INK, 0, "600");
      if (since[k] < 0) return;
      this.write(String(chart.medians[k]), 100, y, 116, INK, 0, "700", seen);
      g.rect(px + X(chart.medians[k]) - 2, top - 22, 4, bottom - top + 44).fill({ color, alpha: 0.55 * seen });
      chart.rows.forEach((row, i) => {
        const shown = ease((since[k] - 0.04 * i) / 0.3);
        // A ring of the panel colour keeps dots apart that nearly touch
        g.circle(px + X(row[k]), top + i * step, 14 * shown).fill(PANEL).circle(px + X(row[k]), top + i * step, 11 * shown).fill(color);
        marks.push([world, i, X(row[k])]);
      });
    });
    this.write(`Each row is one island with ${chart.population} residents`, px, bottom + 94, 28, SOFT);
    return marks;
  }

  /** Two shares of all trips, each as bars on a track that stands for every trip. */
  private trips(chart: Extract<StudyChart, { kind: "trips" }>, since: number[]): StudyShown["marks"] {
    const marks: StudyShown["marks"] = [];
    const groups = [[`Trips that start toward a spring with ${chart.little} units or less`, chart.shares.started_to_little], ["Trips that switch springs while the first still has water", chart.shares.changed_before_empty]] as const;
    groups.forEach(([title, shares], n) => {
      if (since[n] < 0) return;
      const seen = ease(since[n] / 0.3);
      const top = 56 + n * 292;
      this.write(title, 44, top, 36, INK, 0, "600", seen);
      Object.entries(chart.policies).forEach(([rule, world], k) => {
        const y = top + 72 + k * 86;
        const width = (PLOT.bars * shares[rule]) / 100;
        const grown = width * ease(since[n] / 0.7);
        this.write(`${this.worlds[world]}'s rule`, 44, y, 32, SOFT, 0, "500", seen);
        this.art.roundRect(290, y - 26, PLOT.bars, 52, 8).fill({ color: TRACK, alpha: 0.55 * seen });
        if (grown > 0) this.art.roundRect(290, y - 26, Math.max(4, grown), 52, Math.min(8, grown / 2)).fill(worldColour(this.worlds, world));
        this.write(percent(shares[rule]), 1068, y, 64, INK, 0, "700", seen);
        marks.push([world, n, grown]);
      });
    });
    return marks;
  }

  /** Everyone on this island once, one square each, in four rows. Both changes have the same size and weight. */
  private sides(chart: Extract<StudyChart, { kind: "sides" }>, since: number[]): StudyShown["marks"] {
    const marks: StudyShown["marks"] = [];
    const [a, b] = chart.worlds;
    const neither = chart.population - chart.only_first - chart.only_second - chart.both;
    const rows: [string, number, number, number, number][] = [
      [`collapse only in ${this.worlds[a]}`, chart.only_first, worldColour(this.worlds, a), since[0], 1],
      [`collapse only in ${this.worlds[b]}`, chart.only_second, worldColour(this.worlds, b), since[1], 1],
      ["collapse in both", chart.both, NEUTRAL, since[1] - 0.6, 0.8],
      ["collapse in neither", neither, NEUTRAL, since[1] - 0.6, 0.35],
    ];
    this.write(`This island: each square is one of ${chart.population} residents`, 44, 50, 32, SOFT);
    rows.forEach(([title, count, color, passed, alpha], n) => {
      if (passed < 0) return;
      const y = 122 + n * 132;
      const seen = ease(passed / 0.3);
      this.write(String(count), 44, y, 68, INK, 0, "700", seen);
      this.write(title, 142, y + 6, 34, INK, 0, "600", seen);
      const drawn = Math.min(count, Math.floor((count * passed) / 0.7));
      for (let i = 0; i < drawn; i++) this.art.roundRect(44 + i * PLOT.step, y + 44, PLOT.cell, PLOT.cell, 5).fill({ color, alpha });
      marks.push([n === 0 ? a : n === 1 ? b : n === 2 ? "both" : "neither", n, drawn]);
    });
    return marks;
  }
}
