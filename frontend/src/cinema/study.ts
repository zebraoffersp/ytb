/** Charts of the experiment. Every value comes from the storyboard; nothing is worked out here but where it is drawn. */
import { Container, Graphics, Text } from "pixi.js";
import { FILLS, type StudyChart, type StudySpec } from "./cut";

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
export const PLOT = { dots: 600, bars: 760, cell: 27, step: 32, track: 1000, half: 380 };
/** Ground of the charts that fill the picture. A slow drift keeps it alive; it shows no data. */
const GROUND = 0x15212c;
const LINES = 0x1d2d3a;
const FINE = 0x182631;
const MEASURES = { started_to_little: (n: number) => `Trips toward a spring with ${n} units or less`, changed_before_empty: () => "Trips that switched while the first spring still had water" };
type Kind<K extends StudyChart["kind"]> = Extract<StudyChart, { kind: K }>;
const signed = (cost: number, count: number) => (cost * count ? `\u2212${cost * count}` : "0");

/** What is on screen, for the check against the experiment. Marks are [world, place in the chart, pixels]. */
export type StudyShown = { kind: string; texts: string[]; marks: [string, number, number][]; colours: Record<string, string>; box: number[] };

const ease = (u: number) => 1 - (1 - Math.min(1, Math.max(0, u))) ** 3;
const hex = (c: number) => `#${c.toString(16).padStart(6, "0")}`;
export const percent = (v: number) => (v > 0 && v < 1 ? "<1%" : `${Math.round(v)}%`);

export class StudyChartBox extends Container {
  /** Everything but the ground: what the check for text over text measures. */
  readonly content = new Container();
  private readonly ground = new Graphics();
  private readonly lines = new Graphics();
  private readonly art = new Graphics();
  private readonly texts: Text[] = [];
  private used = 0;

  constructor(private readonly worlds: Worlds, private readonly policies: Worlds = {}) {
    super();
    this.ground.rect(0, 0, 1920, 1080).fill(GROUND);
    // The rhombs of the island, so that the ground belongs to the series: fine ones inside large ones
    for (const [step, width, color] of [[32, 1, FINE], [128, 2, LINES]] as const) {
      for (let x = -2560; x < 3300; x += step) this.lines.moveTo(x, -64).lineTo(x + 2400, 1136).moveTo(x, 1136).lineTo(x + 2400, -64);
      this.lines.stroke({ width, color });
    }
    this.content.addChild(this.art);
    this.addChild(this.ground, this.lines, this.content);
  }

  private write(value: string, x: number, y: number, size: number, ink = INK, anchor = 0, weight: "500" | "600" | "700" = "500", alpha = 1): Text {
    if (this.texts.length <= this.used) {
      const t = new Text({ text: "", style: { fontFamily: "Inter", fontSize: size } });
      this.texts.push(t);
      this.content.addChild(t);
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

  draw(view: { spec: StudySpec; alpha: number; rows: number[]; seconds: number } | undefined): StudyShown | null {
    this.visible = !!view;
    if (!view) return null;
    this.alpha = view.alpha;
    this.used = 0;
    this.texts.forEach((t) => (t.visible = false));
    const { chart } = view.spec;
    const full = FILLS.includes(chart.kind);
    this.ground.visible = this.lines.visible = full;
    this.lines.position.set(((view.seconds * 7) % 128) - 128, 0);
    this.art.clear();
    this.art.visible = true;
    if (chart.kind !== "seeds" && chart.kind !== "trips" && chart.kind !== "sides") {
      this.content.position.set(0, 0);
      const box = full ? [0, 0, 1920, 1080] : chart.kind === "score" ? [1130, 270, 1880, 270 + 132 + 104 * view.rows.length] : [40, 330, 680, 800];
      if (!full) this.art.roundRect(box[0], box[1], box[2] - box[0], box[3] - box[1], 20).fill({ color: PANEL, alpha: 0.93 });
      const marks = chart.kind === "medians" ? this.medians(chart, view.rows) : chart.kind === "share" ? this.share(chart, view.rows) : chart.kind === "newly" ? this.newly(chart, view.rows) : chart.kind === "totals" ? this.totals(chart, view.rows) : chart.kind === "score" ? this.score(chart, view.rows) : this.table(chart, view.rows);
      const keys = chart.kind === "score" ? [chart.world] : "worlds" in chart ? chart.worlds : Object.values(chart.policies);
      return this.report(chart.kind, marks, keys, box);
    }
    this.content.position.set(BOX.x, BOX.y);
    // The box is only as high as what it shows, so that the island stays visible until the second group comes
    const h = chart.kind === "seeds" ? BOX.h : HALF[chart.kind] + (BOX.h - HALF[chart.kind]) * ease((view.rows[1] + 0.35) / 0.35);
    this.art.roundRect(0, 0, BOX.w, h, 20).fill({ color: PANEL, alpha: 0.93 });
    const marks = chart.kind === "seeds" ? this.seeds(chart, view.rows) : chart.kind === "trips" ? this.trips(chart, view.rows) : this.sides(chart, view.rows);
    const keys = chart.kind === "sides" ? chart.worlds : Object.values(chart.policies);
    return this.report(chart.kind, marks, keys, [BOX.x, BOX.y, BOX.x + BOX.w, BOX.y + Math.round(h)]);
  }

  private report(kind: string, marks: StudyShown["marks"], keys: string[], box: number[]): StudyShown {
    return { kind, texts: this.texts.filter((t) => t.visible).map((t) => t.text), marks, colours: Object.fromEntries(keys.map((k) => [k, hex(worldColour(this.worlds, k))])), box };
  }

  /** One bar per rule on a track that stands for everything there is. The number comes when it is spoken. */
  private bars(rows: { key: string; rule: string; text: string; width: number; since: number }[], top: number, step: number): StudyShown["marks"] {
    const marks: StudyShown["marks"] = [];
    rows.forEach(({ key, rule, text, width, since }, n) => {
      const y = top + n * step;
      this.write(`Rule ${rule}`, 120, y - 21, 50, INK, 0, "700");
      this.write(this.policies[key], 120, y + 27, 36, SOFT);
      this.art.roundRect(480, y - 42, PLOT.track, 84, 10).fill(TRACK);
      if (since < 0) return;
      const grown = width * ease(since / 0.7);
      if (grown > 0) this.art.roundRect(480, y - 42, Math.max(4, grown), 84, Math.min(10, grown / 2)).fill(worldColour(this.worlds, key));
      this.write(text, 1520, y, 120, INK, 0, "700", ease(since / 0.3));
      marks.push([key, n, grown]);
    });
    return marks;
  }

  private medians(chart: Kind<"medians">, since: number[]): StudyShown["marks"] {
    this.write(`Across ${chart.seeds.length} other islands`, 120, 190, 64, INK, 0, "700");
    this.write(`Residents who collapsed at least once, of ${chart.population}`, 120, 262, 42, SOFT);
    this.write("Median = the middle island", 1800, 190, 42, SOFT, 1);
    const marks = this.bars(Object.entries(chart.policies).map(([rule, key], n) => ({ key, rule, text: String(chart.medians[n]), width: (PLOT.track * chart.medians[n]) / chart.population, since: since[n] })), 376, 136);
    const last = since[since.length - 1];
    if (last >= 0) {
      const [first, ...rest] = Object.keys(chart.policies);
      const islands = chart.seeds.length;
      const text = chart.lower_on.every((v) => v === islands) ? `Rules ${rest.join(" and ")}: fewer than Rule ${first} on all ${islands} islands` : rest.map((p, i) => `Rule ${p}: fewer than Rule ${first} on ${chart.lower_on[i]} of ${islands} islands`).join("; ");
      this.write(text, 120, 768, 44, INK, 0, "600", ease(last / 0.3));
    }
    return marks;
  }

  private share(chart: Kind<"share">, since: number[]): StudyShown["marks"] {
    this.write(`Across ${chart.seeds.length} other islands`, 120, 200, 64, INK, 0, "700");
    this.write(MEASURES[chart.measure](chart.little), 120, 280, 50, SOFT);
    return this.bars(Object.entries(chart.policies).map(([rule, key], n) => ({ key, rule, text: percent(chart.shares[rule]), width: (PLOT.track * chart.shares[rule]) / 100, since: since[n] })), 440, 190);
  }

  /** One tile per island, filled where somebody collapsed only under the first rule. */
  private newly(chart: Kind<"newly">, since: number[]): StudyShown["marks"] {
    const marks: StudyShown["marks"] = [];
    const [[first, key], [second]] = Object.entries(chart.policies);
    this.write(`Across ${chart.seeds.length} other islands`, 120, 200, 64, INK, 0, "700");
    this.write(`Residents who collapsed only under Rule ${first}, not under Rule ${second}`, 120, 280, 50, SOFT);
    chart.newly.forEach((count, i) => {
      const [x, y] = [120 + 70 + i * 140, 430];
      const tile = (scale: number) => [x, y - 38 * scale, x + 62 * scale, y, x, y + 38 * scale, x - 62 * scale, y];
      this.art.poly(tile(1)).fill(TRACK);
      if (since[0] < 0) return;
      const grown = ease((since[0] - 0.05 * i) / 0.3);
      if (count > 0 && grown > 0) this.art.poly(tile(grown)).fill(worldColour(this.worlds, key));
      marks.push([key, i, count > 0 ? grown : 0]);
    });
    const row = (n: number, value: string, note: string, y: number) => {
      if (since[n] < 0) return;
      const seen = ease(since[n] / 0.3);
      const big = this.write(value, 120, y, 124, INK, 0, "700", seen);
      this.write(note, 120 + big.width + 30, y + 12, 46, SOFT, 0, "500", seen);
    };
    row(0, `${chart.newly.filter((v) => v > 0).length} of ${chart.seeds.length}`, "islands had some", 590);
    row(1, String(chart.median), "residents on the median island", 740);
    return marks;
  }

  /** Two worlds on the island of the episode, in a small box beside the map. */
  private totals(chart: Kind<"totals">, since: number[]): StudyShown["marks"] {
    const marks: StudyShown["marks"] = [];
    this.write("Our original island", 76, 378, 46, INK, 0, "700");
    this.write("Residents who collapsed at least once", 76, 430, 31, SOFT);
    chart.worlds.forEach((key, n) => {
      if (since[n] < 0) return;
      const y = 520 + n * 156;
      const seen = ease(since[n] / 0.3);
      const width = ((PLOT.half * chart.counts[n]) / chart.population) * ease(since[n] / 0.7);
      this.write(this.worlds[key], 76, y - 24, 40, INK, 0, "600", seen);
      this.art.roundRect(76, y + 14, PLOT.half, 40, 8).fill({ color: TRACK, alpha: seen });
      if (width > 0) this.art.roundRect(76, y + 14, Math.max(4, width), 40, Math.min(8, width / 2)).fill(worldColour(this.worlds, key));
      this.write(String(chart.counts[n]), 500, y + 12, 120, INK, 0, "700", seen);
      marks.push([key, n, width]);
    });
    return marks;
  }

  /** Everyone on the island once, one square each. Both changes have the same size and weight. */
  private table(chart: Kind<"table">, since: number[]): StudyShown["marks"] {
    const marks: StudyShown["marks"] = [];
    const [a, b] = chart.worlds;
    const rows: [string, string, number, number, number][] = [
      [a, `collapsed only in ${this.worlds[a]}`, chart.only_first, worldColour(this.worlds, a), 1],
      [b, `collapsed only in ${this.worlds[b]}`, chart.only_second, worldColour(this.worlds, b), 1],
      ["both", "collapsed in both", chart.both, NEUTRAL, 0.85],
      ["neither", "collapsed in neither", chart.population - chart.only_first - chart.only_second - chart.both, NEUTRAL, 0.4],
    ];
    this.write(`Our original island: ${chart.population} residents`, 120, 190, 56, INK, 0, "700");
    rows.forEach(([key, title, count, color, alpha], n) => {
      if (since[n] < 0) return;
      const y = 300 + n * 142;
      const seen = ease(since[n] / 0.3);
      this.write(String(count), 120, y + 24, 116, INK, 0, "700", seen);
      this.write(title, 300, y, 46, INK, 0, "600", seen);
      const drawn = Math.min(count, Math.floor((count * since[n]) / 0.7));
      for (let i = 0; i < drawn; i++) this.art.roundRect(300 + i * 40, y + 36, 33, 33, 6).fill({ color, alpha });
      marks.push([key, n, drawn]);
    });
    this.art.visible = marks.some(([, , drawn]) => drawn > 0); // an empty drawing would count as a mark in the corner
    return marks;
  }

  /** The sum behind one choice, one line after the other: water, minus steps, minus residents on the way. */
  private score(chart: Kind<"score">, since: number[]): StudyShown["marks"] {
    const marks: StudyShown["marks"] = [];
    const [left, top, first, second] = [1170, 270, 1650, 1810];
    const far = chart.steps[0] > chart.steps[1];
    const rows: [string, string[]][] = [["Water", chart.water.map(String)], ["Steps", chart.steps.map((v) => signed(chart.step_cost, v))]];
    if (chart.others) rows.push(["Others on the way", chart.others.map((v) => signed(chart.crowd_cost, v))]);
    rows.push(["Score", chart.scores.map(String)]);
    const last = rows.length - 1;
    const height = 104 + 104 * rows.length;
    if (since[last] >= 0) this.art.roundRect(first - 76, top + 14, 152, height, 14).stroke({ width: 5, color: 0xffd27a, alpha: ease(since[last] / 0.3) });
    this.write(far ? "Far" : "Near", first, top + 58, 44, INK, 0.5, "700");
    this.write(far ? "Near" : "Far", second, top + 58, 44, INK, 0.5, "700");
    rows.forEach(([title, values], n) => {
      if (since[n] < 0) return;
      const y = top + 154 + n * 104;
      const seen = ease(since[n] / 0.3);
      if (n === last) this.art.rect(left, y - 52, 1840 - left, 3).fill({ color: SOFT, alpha: seen });
      const crowd = !!chart.others && n === 2;
      this.write(title, left, crowd ? y - 20 : y, crowd ? 38 : 46, n === last ? INK : SOFT, 0, "600", seen);
      if (crowd) this.write(`${signed(chart.crowd_cost, 1)} for each`, left, y + 24, 36, SOFT, 0, "500", seen);
      values.forEach((v, i) => this.write(v, i ? second : first, y, n === last ? 88 : 68, INK, 0.5, "700", seen));
      marks.push([chart.world, n, 1]);
    });
    return marks;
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
