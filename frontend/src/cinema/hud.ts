/** Text, bars, chart and timeline on top of the picture. All numbers are read from the replay at the shown event. */
import { Container, Graphics, Text } from "pixi.js";
import { clothOf, shade } from "./art";
import { FILLS } from "./cut";
import type { Replay } from "./replay";
import { StudyChartBox, worldColour, type Worlds } from "./study";
import type { View } from "./view";
import { FALLEN, HEAT, heatStep } from "./world";

const FONT = "Inter";
const INK = 0xf3f6f8;
const SOFT = 0xb4c0ca;
const PANEL = 0x101820;
/** Checked for colour-blind separation and contrast on the panel colour. Bars, lines and labels share them. */
const FIELD: Record<string, { index: number; name: string; color: number }> = {
  health: { index: 0, name: "Health", color: 0x199e70 },
  hunger: { index: 1, name: "Hunger", color: 0xc98500 },
  thirst: { index: 2, name: "Thirst", color: 0x3987e5 },
};
const ALLOWED_DOWN = ["REST", "EAT", "DRINK"];
const BLOCKED_DOWN = ["WALK", "GATHER"];
const number = (n: number) => n.toLocaleString("en-US");

/** Sizes of a HUD that can be read on a phone. The normal sizes stay as they were for the first pilot. */
const LARGE = { block: 1.35, clock: 1.3, notice: 1.2, abilities: 1.15 };
const BANNER = 690; // width to which the name of a new world grows; a longer one would reach the values above the resident
let sharp = 1; // texture detail, so that enlarged text is not blurred

function label(size: number, weight: "500" | "600" | "700" = "600", fill = INK): Text {
  return new Text({ text: "", resolution: sharp, style: { fontFamily: FONT, fontSize: size, fontWeight: weight, fill } });
}
const write = (t: Text, value: string) => {
  if (t.text !== value) t.text = value;
};

/** A rounded tag whose background follows its text. */
class Tag extends Container {
  readonly text: Text;
  private readonly back = new Graphics();
  private key = "";
  constructor(size: number, private readonly color = PANEL, ink = INK, private readonly pad = 14) {
    super();
    this.text = label(size, "700", ink);
    this.text.anchor.set(0.5);
    this.addChild(this.back, this.text);
  }
  set(value: string, dot?: number) {
    if (this.key === value + dot) return;
    this.key = value + dot;
    write(this.text, value);
    const h = this.text.height + this.pad * 0.7;
    const w = this.text.width + this.pad * 2 + (dot === undefined ? 0 : 22);
    this.text.x = dot === undefined ? 0 : 11;
    this.back.clear().roundRect(-w / 2, -h / 2, w, h, h / 2).fill({ color: this.color, alpha: 0.86 });
    if (dot !== undefined) this.back.circle(-w / 2 + this.pad + 6, 0, 8).fill(dot);
  }
}

/** Must be called before a Hud is made: its texts are created with it. */
export const textDetail = (large: boolean) => void (sharp = large ? LARGE.block : 1);

export class Hud extends Container {
  private readonly anchored = new Container();
  private readonly tags = new Map<string, Tag>();
  private readonly fixed = new Container();
  private readonly status = new Container();
  private readonly clock = new Container();
  private readonly disclosure = new Tag(24, 0xf3f6f8, 0x101820, 18);
  private readonly day = label(58, "700");
  private readonly hour = label(28, "500", SOFT);
  private readonly lapse = new Tag(20, PANEL, 0xffd9a0);
  private readonly heading = label(26, "700");
  private readonly bars = new Graphics();
  private readonly barNames: Text[] = [];
  private readonly barValues: Text[] = [];
  private readonly carried = label(22, "500", SOFT);
  private readonly timeline = new Graphics();
  private readonly dayMarks: Text[] = [];
  private readonly chart = new Container();
  private readonly chartArt = new Graphics();
  private readonly chartTexts: Text[] = [];
  private readonly chip = new Tag(34, PANEL, INK, 24);
  private readonly abilities = new Container();
  private readonly stats = new Container();
  private readonly statTexts: Text[] = [];
  private readonly subtitle = new Container();
  private readonly subtitleBack = new Graphics();
  private readonly subtitleTexts: Text[];
  private readonly headline = new Container();
  private readonly gauges = new Graphics();
  private readonly panel = new Container();
  private readonly panelArt = new Graphics();
  private readonly panelTexts = [0, 1, 2].flatMap(() => [label(50, "700"), label(22, "500", SOFT)]);
  private readonly legend = new Container();
  private readonly legendArt = new Graphics();
  private readonly legendTexts: Text[] = [];
  shownValues: Record<string, unknown> = {};
  private readonly large: boolean;
  private readonly contextual: boolean;
  private readonly statusBack = new Graphics();
  private readonly outro = new Container();
  private readonly worldTag: Tag | null = null;
  private readonly study: StudyChartBox | null = null;

  /** `worldName`: which of several worlds this is; it stays on screen all the time. */
  constructor(private readonly replay: Replay, private readonly w: number, private readonly h: number, size?: "large" | "contextual", worldName?: string, worlds: Worlds = {}, world = "", policies: Worlds = {}) {
    super();
    const large = (this.large = !!size);
    this.contextual = size === "contextual";
    this.subtitleTexts = [0, 1].map(() => label(this.contextual ? 56 : large ? 48 : 40, "600"));
    this.statusBack.roundRect(40, h - 288, 390, 204, 16).fill({ color: PANEL, alpha: 0.8 });
    this.status.addChild(this.statusBack);
    const room = this.contextual ? 14 : 0; // "Day 20" touches the edge otherwise
    this.clock.addChild(new Graphics().roundRect(w - 270 - room, 36, 230 + room, 116, 16).fill({ color: PANEL, alpha: 0.8 }));
    this.disclosure.set("COMPUTER SIMULATION");
    this.disclosure.position.set(40 + this.disclosure.width / 2, 62);
    this.day.position.set(w - 246, 44);
    this.hour.position.set(w - 246, 108);
    this.lapse.position.set(w - 155, 178);
    this.heading.position.set(88, h - 272);
    Object.values(FIELD).forEach((f, i) => {
      const [n, v] = [label(22, "500", SOFT), label(24, "700")];
      n.position.set(62, h - 228 + i * 36);
      n.text = f.name;
      v.anchor.set(1, 0);
      v.position.set(410, h - 229 + i * 36);
      this.barNames.push(n);
      this.barValues.push(v);
    });
    this.carried.position.set(62, h - 120);
    this.status.addChild(this.heading, this.bars, ...this.barNames, ...this.barValues, this.carried);
    this.clock.addChild(this.day, this.hour, this.lapse);
    this.day.x -= room;
    this.hour.x -= room;
    if (this.contextual) this.day.y -= 5;
    if (this.contextual) this.hour.y += 3;
    this.fixed.addChild(this.disclosure, this.clock, this.status, this.timeline);
    for (const d of [1, 10, 20, 30]) {
      const t = label(large ? 24 : 18, "500", SOFT);
      t.text = `Day ${d}`;
      t.anchor.set(0.5, 0);
      t.position.set(this.timeX((d - 0.5) * 24) + (large && d === 1 ? 20 : 0), h - (large ? 39 : 34));
      this.dayMarks.push(t);
      this.fixed.addChild(t);
    }
    this.chart.addChild(this.chartArt);
    this.chip.position.set(w / 2, 66);
    this.buildAbilities();
    for (const [size, y, ink] of [[64, 0, INK], [24, 74, SOFT], [64, 124, 0xffb37a], [24, 198, SOFT]] as const) {
      const t = label(size, size > 30 ? "700" : "500", ink);
      t.position.set(28, 18 + y);
      this.statTexts.push(t);
    }
    this.stats.addChild(new Graphics().roundRect(0, 0, 450, 262, 16).fill({ color: PANEL, alpha: 0.86 }), ...this.statTexts);
    this.stats.position.set(w - 490, h - 346);
    this.subtitleTexts.forEach((t) => t.anchor.set(0.5));
    this.subtitle.addChild(this.subtitleBack, ...this.subtitleTexts);
    this.panel.addChild(this.panelArt, ...this.panelTexts);
    this.legend.addChild(this.legendArt);
    this.legend.position.set(40, 104);
    if (large) this.enlarge();
    if (worldName) {
      this.worldTag = new Tag(34, PANEL, INK, 20);
      this.worldTag.set(worldName, worldColour(worlds, world));
      this.study = new StudyChartBox(worlds, policies);
      this.addChild(this.study);
      this.fixed.addChild(this.worldTag);
      this.legend.y += 86;
    }
    this.addChild(this.anchored, this.gauges, this.outro, this.fixed, this.legend, this.chart, this.panel, this.abilities, this.stats, this.chip, this.subtitle, this.headline);
  }

  /** With fewer things on screen, those that stay can be larger. */
  private get block() {
    return this.contextual ? 1.5 : LARGE.block;
  }
  private get bottom() {
    return this.h - (this.contextual ? 262 : 232);
  }

  /** Bigger blocks. Those in the lower corners move above the subtitles, which now need the whole width. */
  private enlarge() {
    const { w, h } = this;
    const { clock, notice, abilities } = LARGE;
    const block = this.block;
    const bottom = this.bottom;
    this.status.scale.set(block);
    this.status.position.set(40 * (1 - block), bottom - (h - 84) * block);
    for (const c of [this.chart, this.panel]) {
      c.scale.set(block);
      c.position.set((w - 40) * (1 - block), bottom - (h - 84) * block);
    }
    this.stats.scale.set(block);
    this.stats.position.set(w - 40 - 450 * block, bottom - 262 * block);
    this.clock.scale.set(clock);
    this.clock.position.set((w - 40) * (1 - clock), 36 * (1 - clock));
    this.disclosure.scale.set(notice);
    this.disclosure.x = 40 + this.disclosure.width / 2;
    this.legend.scale.set(block);
    this.legend.position.set(40, 112);
    this.chip.scale.set(notice);
    this.abilities.scale.set(abilities);
    this.abilities.position.set((w / 2) * (1 - abilities), 172 - 160 * abilities);
  }

  private timeX = (tick: number) => 40 + ((this.w - 80) * tick) / this.replay.bundle.last_tick;

  private buildAbilities() {
    [...ALLOWED_DOWN, ...BLOCKED_DOWN].forEach((word, i) => {
      const allowed = i < ALLOWED_DOWN.length;
      const card = new Container();
      const art = new Graphics().roundRect(-80, -34, 160, 68, 14).fill({ color: PANEL, alpha: allowed ? 0.92 : 0.6 });
      const [x, y] = [-56, 0];
      if (allowed) art.moveTo(x - 9, y).lineTo(x - 2, y + 8).lineTo(x + 11, y - 9).stroke({ width: 4, color: 0x5fd6a4, cap: "round", join: "round" });
      else art.moveTo(x - 8, y - 8).lineTo(x + 8, y + 8).moveTo(x + 8, y - 8).lineTo(x - 8, y + 8).stroke({ width: 4, color: 0xf08a80, cap: "round" });
      const t = label(24, "700", allowed ? INK : 0x8d9aa5);
      t.text = word;
      t.anchor.set(0.5);
      t.x = 14;
      card.addChild(art, t);
      card.position.set(this.w / 2 + (i - 2) * 176, 160);
      this.abilities.addChild(card);
    });
  }

  private placed: { tag: Tag; fixed: boolean }[] = [];

  /** The card of the resident shows only the needs this scene is about. */
  private layStatus(fields: string[]) {
    const top = this.h - 84 - (64 + 36 * fields.length);
    this.statusBack.clear().roundRect(40, top, 390, 64 + 36 * fields.length, 16).fill({ color: PANEL, alpha: 0.8 });
    this.heading.y = top + 14;
    this.carried.visible = false;
    Object.keys(FIELD).forEach((key, i) => {
      const row = fields.indexOf(key);
      this.barNames[i].visible = this.barValues[i].visible = row >= 0;
      this.barNames[i].y = top + 54 + row * 36;
      this.barValues[i].y = this.barNames[i].y - 1;
    });
  }

  /** Moves name tags sideways until none covers another. The push grows from zero while two tags come close, so nothing jumps. */
  private separate() {
    const near = 24;
    for (let pass = 0; pass < 12; pass++)
      this.placed.forEach((a, i) =>
        this.placed.slice(i + 1).forEach((b) => {
          if (a.fixed && b.fixed) return;
          const high = (a.tag.height + b.tag.height) / 2 + near - Math.abs(a.tag.y - b.tag.y);
          const wide = (a.tag.width + b.tag.width) / 2 + 6 - Math.abs(a.tag.x - b.tag.x);
          if (high <= 0 || wide <= 0) return;
          const push = wide * Math.min(1, high / near);
          const side = a.tag.x <= b.tag.x ? 1 : -1;
          a.tag.x -= side * push * (a.fixed ? 0 : b.fixed ? 1 : 0.5);
          b.tag.x += side * push * (b.fixed ? 0 : a.fixed ? 1 : 0.5);
        }),
      );
  }

  private parts = () => ["clock", "status", "timeline"].filter((n) => ({ clock: this.clock, status: this.status, timeline: this.timeline })[n]!.visible);

  /** Where every visible block of text is, for the check that nothing covers anything. */
  private boxes(): Record<string, number[]> {
    const found: [string, Container][] = [["notice", this.disclosure], ["clock", this.clock], ["status", this.status], ["timeline", this.timeline], ["chart", this.chart], ["panel", this.panel], ["legend", this.legend],
      ["chip", this.chip], ["abilities", this.abilities], ["subtitle", this.subtitle]]; // prettier-ignore
    if (this.worldTag) found.push(["world", this.worldTag]);
    if (this.study?.visible) found.push(["study", this.study.content]);
    for (const [key, tag] of this.tags) found.push([`tag ${key}`, tag]);
    return Object.fromEntries(found.filter(([, c]) => c.visible).map(([n, c]) => {
      const b = c.getBounds();
      return [n, [b.x, b.y, b.x + b.width, b.y + b.height].map(Math.round)];
    }));
  }

  /** Name of the series at the end. The picture stays alive behind it. */
  private drawOutro(view: View) {
    this.outro.visible = !!view.outro;
    if (!view.outro) return;
    if (!this.outro.children.length) {
      const [cx, cy] = [this.w / 2, this.h / 2];
      const tile = new Graphics();
      tile.poly([cx, cy - 250, cx + 96, cy - 202, cx, cy - 154, cx - 96, cy - 202]).fill(0x86b05a).poly([cx - 96, cy - 202, cx, cy - 154, cx, cy - 122, cx - 96, cy - 170]).fill(0x8a5f3c).poly([cx + 96, cy - 202, cx, cy - 154, cx, cy - 122, cx + 96, cy - 170]).fill(0x6e4a2e);
      tile.ellipse(cx, cy - 202, 34, 17).fill(0x46aeda);
      this.outro.addChild(new Graphics().rect(0, 0, this.w, this.h).fill({ color: 0x0b1117, alpha: 0.82 }), tile);
      view.outro.texts.forEach((text, i) => {
        const t = new Text({ text, style: { fontFamily: FONT, fontSize: i ? 46 : 128, fontWeight: i ? "500" : "700", fill: i ? SOFT : INK, letterSpacing: i ? 0 : 4 } });
        t.anchor.set(0.5);
        t.position.set(cx, cy + (i ? 100 : -10));
        this.outro.addChild(t);
      });
    }
    this.outro.alpha = view.outro.alpha;
  }

  private tag(key: string, size: number, color = PANEL): Tag {
    let tag = this.tags.get(key);
    if (!tag) {
      tag = new Tag(size, color);
      this.tags.set(key, tag);
      this.anchored.addChild(tag);
    }
    tag.visible = true;
    return tag;
  }

  draw(view: View, seq: number, project: (x: number, y: number) => { x: number; y: number }, feet: (npc: number) => { x: number; y: number }, tileCentre: (tile: number) => { x: number; y: number }) {
    const { replay } = this;
    const hero = replay.bundle.npcs[view.hero];
    const needs = replay.needs[view.hero].at(seq);
    const held = replay.inventory[view.hero].at(seq);
    this.shownValues = { seq, labels: {} };
    this.fixed.visible = !view.headline;
    // The collapse map needs the lower right corner, so its large panel takes the place of the resident's values.
    const swapped = this.large && (view.panel?.spec.kind === "collapses" || view.panel?.spec.kind === "totals" || (this.contextual && view.panel?.spec.kind === "springs"));
    this.status.visible = !swapped;
    if (this.large) this.panel.x = swapped ? 40 - (this.w - 490) * this.block : (this.w - 40) * (1 - this.block);
    if (this.contextual) {
      const parts = view.outro ? [] : (view.show ?? []);
      this.clock.visible = parts.includes("clock");
      this.status.visible = parts.includes("status");
      this.timeline.visible = parts.includes("timeline");
      this.dayMarks.forEach((t) => (t.visible = this.timeline.visible));
      this.layStatus(view.status ?? []);
    }
    if (this.worldTag) {
      // A chart that fills the picture speaks of other islands or of two worlds, so no single world is named beside it
      this.worldTag.visible = !view.outro && !(view.study && FILLS.includes(view.study.spec.chart.kind));
      this.worldTag.scale.set(1);
      const scale = 1 + Math.min(0.4, Math.max(0.08, BANNER / this.worldTag.width - 1)) * (view.banner ?? 0);
      this.worldTag.scale.set(scale);
      this.worldTag.position.set(40 + this.worldTag.width / 2, 108 + this.worldTag.height / 2);
    }
    write(this.day, `Day ${replay.day(view.time)}`);
    write(this.hour, `Hour ${replay.hour(view.time)}`);
    this.lapse.visible = view.speed > 5;
    if (this.lapse.visible) this.lapse.set("TIME-LAPSE");
    write(this.heading, `Resident ${hero.id.slice(4)}`);
    write(this.carried, `Carries: water ${held[1]}, food ${held[0]}`);
    this.bars.clear().circle(70, this.h - 256, 9).fill(clothOf(hero.id));
    if (this.contextual) this.bars.clear().circle(70, this.heading.y + 16, 9).fill(clothOf(hero.id));
    const widths: Record<string, number> = {};
    Object.entries(FIELD).forEach(([key, f], i) => {
      const value = needs[f.index];
      write(this.barValues[i], String(value));
      if (this.contextual && !view.status?.includes(key)) return void (widths[key] = 2 * value);
      const y = this.contextual ? this.barNames[i].y + 9 : this.h - 219 + i * 36;
      this.bars.roundRect(150, y, 200, 12, 4).fill(shade(f.color, 0.35));
      widths[key] = 2 * value;
      if (value) this.bars.roundRect(150, y, 2 * value, 12, Math.min(4, value)).fill(f.color);
    });
    this.drawTimeline(view, seq);
    for (const tag of this.tags.values()) tag.visible = false;
    const labels: Record<string, string> = {};
    this.placed = [];
    let vital: string | undefined;
    if (view.vitals) {
      const p = feet(view.hero);
      const s = project(p.x, p.y);
      const tag = needs[0] < 50 ? this.tag("vital", 60, 0xa93226) : this.tag("vital well", 60, 0x1f6b4c); // red only while health is low
      vital = `${hero.id.slice(4)} health: ${needs[0]}`;
      tag.set(vital);
      tag.alpha = view.vitals;
      tag.position.set(s.x, s.y - 262);
      this.placed.push({ tag, fixed: true });
    }
    if (!view.headline && !view.outro)
      for (const id of new Set(this.contextual ? view.names : [hero.id, ...view.names])) {
        if (view.vitals && id === hero.id) continue;
        const p = feet(Number(id.slice(4)));
        const s = project(p.x, p.y - 44 * Math.min(2.1, Math.max(1, 1.05 / view.camera.zoom)));
        const tag = this.tag(id, this.large ? 36 : 26); // one size: a tag is made once, so a size by zoom would depend on the frame drawn first
        tag.set(id.slice(4), clothOf(id));
        if (view.below?.includes(id)) tag.position.set(s.x, project(p.x, p.y).y + 62);
        else tag.position.set(s.x, s.y - (this.large ? 26 : 18));
        this.placed.push({ tag, fixed: false });
      }
    this.gauges.clear();
    const gauges: Record<string, number> = {};
    for (const spring of view.springs) {
      if (!spring.label) continue;
      const c = tileCentre(spring.tile);
      // On the side of the tile that faces away from the followed resident
      const above = feet(view.hero).y > c.y + 20;
      const s = project(c.x, c.y + (above ? -26 : 20));
      const tag = spring.big ? this.tag(`big${spring.tile}`, 60, 0x1c5f9c) : this.tag(`spring${spring.tile}`, this.large ? 40 : 28);
      labels[spring.tile] = `${spring.label}: ${replay.stock[spring.tile].at(seq)}`;
      tag.set(labels[spring.tile], spring.big ? undefined : 0x46aeda);
      tag.alpha = spring.alpha;
      const k = this.large ? 1.4 : 1;
      tag.position.set(s.x, s.y + (above ? -26 : 26) * k);
      if (spring.beside) {
        const p = project(c.x, c.y);
        tag.position.set(p.x + 52 * view.camera.zoom + tag.width / 2, p.y);
      }
      if (spring.big) tag.position.set(s.x, project(c.x, c.y).y + 150);
      this.placed.push({ tag, fixed: true });
      if (spring.gauge) {
        const [stock, cap] = [replay.stock[spring.tile].at(seq), replay.bundle.cap[spring.tile]];
        const width = this.large ? 220 : 160;
        gauges[spring.tile] = (width * stock) / cap;
        const top = spring.beside ? tag.y + 28 * k : s.y + (above ? -68 - (this.large ? 6 : 0) : 54) * k;
        this.bar(this.gauges, tag.x - width / 2, top, width, gauges[spring.tile], HEAT[heatStep(stock, cap)], this.large ? 18 : 12);
      }
    }
    if (this.contextual) this.separate();
    this.drawChart(view, seq);
    this.chip.visible = !!view.chip;
    if (view.chip) {
      this.chip.set(view.chip.text);
      this.chip.alpha = view.chip.alpha;
    }
    this.abilities.visible = view.abilities > 0;
    this.abilities.alpha = view.abilities;
    this.drawStats(view, seq);
    const panel = this.drawPanel(view, seq);
    const legend = this.drawLegend(view);
    const study = this.study?.draw(view.study);
    this.drawSubtitle(view);
    this.drawHeadline(view);
    this.drawOutro(view);
    this.shownValues = {
      seq, day: this.day.text, hour: this.hour.text, name: this.heading.text, carried: this.carried.text, bars: this.barValues.map((t) => Number(t.text)), widths, labels,
      chip: view.chip && this.chip.text.text, subtitle: this.subtitle.visible ? this.subtitleTexts.filter((t) => t.visible).map((t) => t.text) : null,
      stats: this.stats.visible ? this.statTexts.map((t) => t.text) : null,
      disclosure: this.fixed.visible && this.disclosure.text.text,
      ...(this.worldTag?.visible && this.fixed.visible ? { world: this.worldTag.text.text } : {}),
      ...(this.contextual || this.status.visible ? {} : { resident_values: false }), ...(this.contextual && !view.headline ? { parts: this.parts(), needs: view.status ?? [], boxes: this.boxes(), ...(vital ? { vital } : {}), ...(view.outro ? { outro: view.outro.texts } : {}) } : {}), ...(panel ? { panel } : {}), ...(study ? { study } : {}), ...(legend ? { legend } : {}), ...(Object.keys(gauges).length ? { gauges } : {}),
    };
  }

  private drawTimeline(view: View, seq: number) {
    const { bundle } = this.replay;
    const y = this.h - 54;
    const g = this.timeline.clear().roundRect(24, this.h - 72, this.w - 48, 64, 14).fill({ color: PANEL, alpha: 0.8 }).roundRect(40, y, this.w - 80, 8, 4).fill(0x33424f);
    const now = this.timeX(view.time);
    g.rect(40, y, Math.max(0, now - 40), 8).fill(0x8ea3b3);
    // Hours that the followed resident had already spent at zero health
    let start = -1;
    for (let t = 1; t <= Math.ceil(view.time); t++) {
      const down = t <= view.time && this.replay.needs[view.hero].at(Math.min(seq, bundle.ticks[t - 1].last_seq))[0] === 0;
      if (down && start < 0) start = t - 1;
      if (start >= 0 && (!down || t === Math.ceil(view.time))) {
        g.rect(this.timeX(start), y - 3, Math.max(2, this.timeX(down ? t : t - 1) - this.timeX(start)), 14).fill(0xff7a45);
        start = -1;
      }
    }
    for (let d = 1; d < 30; d++) g.rect(this.timeX(d * 24), y, 1, 8).fill(PANEL);
    g.circle(now, y + 4, 9).fill(INK);
  }

  private chartText(i: number, value: string, x: number, y: number, ink: number, anchor: number, size = 18) {
    while (this.chartTexts.length <= i) {
      const t = label(18, "500");
      this.chartTexts.push(t);
      this.chart.addChild(t);
    }
    const t = this.chartTexts[i];
    write(t, value);
    if (t.style.fontSize !== size) t.style.fontSize = size;
    t.style.fill = ink;
    t.anchor.set(anchor, 0.5);
    t.position.set(x, y);
    t.visible = true;
  }

  private drawChart(view: View, seq: number) {
    this.chart.visible = !!view.chart;
    if (!view.chart) return;
    const { spec, alpha } = view.chart;
    this.chart.alpha = alpha;
    const many = spec.fields.length > 1;
    const [left, top, width, height] = [this.w - 490, this.h - 346, 450, 262];
    const [px, py, pw, ph] = [left + 58, top + (many ? 92 : 64), width - 138, height - (many ? 132 : 104)];
    const X = (tick: number) => px + (pw * (tick - spec.from_tick)) / (spec.to_tick - spec.from_tick);
    const Y = (v: number) => py + ph * (1 - v / 100);
    const g = this.chartArt.clear().roundRect(left, top, width, height, 16).fill({ color: PANEL, alpha: 0.88 });
    this.chartTexts.forEach((t) => (t.visible = false));
    let n = 0;
    this.chartText(n++, spec.title, left + 24, top + 30, INK, 0, 22);
    for (const v of [0, 50, 100]) {
      g.rect(px, Y(v), pw, 1).fill(0x33424f);
      this.chartText(n++, String(v), px - 10, Y(v), SOFT, 1);
    }
    const days = (spec.to_tick - spec.from_tick) / 24;
    for (let d = 0; d <= days; d += days > 10 ? 5 : 2) {
      const first = spec.from_tick / 24 + d;
      this.chartText(n++, `Day ${first + 1}`, X(spec.from_tick + d * 24), py + ph + 20, SOFT, 0.5, 16);
    }
    const last = Math.min(view.time, spec.to_tick);
    const ends: { y: number; f: (typeof FIELD)[string]; value: number }[] = [];
    let legend = left + 24;
    for (const key of spec.fields) {
      const f = FIELD[key];
      const value = this.replay.needs[view.hero].at(seq)[f.index];
      let begun = false;
      for (let t = spec.from_tick; t <= Math.floor(last); t++) {
        const at = t ? this.replay.bundle.ticks[t - 1].last_seq : 0;
        const v = this.replay.needs[view.hero].at(at)[f.index];
        if (begun) g.lineTo(X(t), Y(v));
        else g.moveTo(X(t), Y(v));
        begun = true;
      }
      g.lineTo(X(last), Y(value)).stroke({ width: 3, color: f.color, join: "round", cap: "round" });
      g.circle(X(last), Y(value), 7).fill(PANEL).circle(X(last), Y(value), 5).fill(f.color);
      ends.push({ y: Y(value), f, value });
      if (many) {
        g.roundRect(legend, top + 58, 18, 4, 2).fill(f.color);
        this.chartText(n++, f.name, legend + 26, top + 60, SOFT, 0);
        legend += 112;
      }
    }
    ends.sort((a, b) => a.y - b.y);
    ends.forEach((e, i) => {
      if (i && e.y - ends[i - 1].y < 22) e.y = ends[i - 1].y + 22;
      this.chartText(n++, String(e.value), X(last) + 14, e.y, INK, 0, 20);
    });
  }

  private drawStats(view: View, seq: number) {
    this.stats.visible = !!view.waterLeft;
    if (!view.waterLeft) return;
    this.stats.alpha = view.waterLeft.alpha;
    const [x, y] = this.replay.tileAt(view.hero, this.replay.tick(view.time));
    const near = this.replay.within(x, y, view.waterLeft.steps);
    write(this.statTexts[0], number(this.replay.total(5, seq)));
    write(this.statTexts[1], "units of water on the island");
    write(this.statTexts[2], number(this.replay.total(5, seq, near)));
    write(this.statTexts[3], `within ${view.waterLeft.steps} steps of ${this.replay.bundle.npcs[view.hero].id.slice(4)}`);
    this.statTexts[2].alpha = this.statTexts[3].alpha = view.waterLeft.near;
  }

  private bar(g: Graphics, x: number, y: number, width: number, filled: number, color: number, height = 12) {
    g.roundRect(x - 3, y - 3, width + 6, height + 6, 7).fill({ color: PANEL, alpha: 0.9 }).roundRect(x, y, width, height, 4).fill(0x33424f);
    if (filled) g.roundRect(x, y, filled, height, Math.min(4, filled / 2)).fill(color);
  }

  /** Two or three large values with their meaning. Returns the texts as shown. */
  private drawPanel(view: View, seq: number): string[] | null {
    this.panel.visible = !!view.panel;
    if (!view.panel) return null;
    const { spec, alpha, second } = view.panel;
    const { replay } = this;
    const { bundle } = replay;
    const rows: { value: string; note: string; ink: number; share?: number; picked?: boolean }[] = [];
    if (spec.kind === "compare")
      spec.tiles!.forEach(([x, y], i) => {
        const tile = y * bundle.size + x;
        const steps = replay.steps(...replay.tileAt(view.hero, spec.tick!), tile);
        const stock = replay.stock[tile].at(seq);
        const picked = second && i === 0;
        rows.push({ value: `${stock} of ${bundle.cap[tile]} units`, note: `${steps} step${steps === 1 ? "" : "s"} away${picked ? " · the rule picks this one" : ""}`, ink: INK, share: stock / bundle.cap[tile], picked });
      });
    if (spec.kind === "collapses") {
      const fallen = replay.collapses.filter((c) => c.seq <= seq);
      rows.push({ value: number(fallen.length), note: "collapses so far", ink: FALLEN.empty }, { value: number(new Set(fallen.map((c) => c.npc)).size), note: "different residents", ink: INK });
      if (second) rows.push({ value: number(fallen.filter((c) => c.stocked).length), note: "on a tile that held food or water", ink: FALLEN.stocked });
    }
    if (spec.kind === "totals") {
      const fallen = replay.collapses.filter((c) => c.seq <= seq);
      rows.push({ value: number(new Set(fallen.map((c) => c.npc)).size), note: "residents collapsed", ink: INK }, { value: number(fallen.length), note: "collapses in all", ink: FALLEN.empty });
      rows.push({ value: number(fallen.filter((c) => c.stocked).length), note: "with food or water beneath", ink: FALLEN.stocked });
    }
    if (spec.kind === "springs") {
      const springs = replay.stock.filter((_, tile) => bundle.terrain[tile] === 5);
      const full = springs.filter((s, i) => s.at(seq) === bundle.cap[bundle.terrain.map((t, tile) => (t === 5 ? tile : -1)).filter((t) => t >= 0)[i]]).length;
      rows.push({ value: number(replay.total(5, seq)), note: "units of water in the springs", ink: INK }, { value: `${full} of ${springs.length}`, note: "springs are full", ink: 0x86bdf5 });
    }
    const step = spec.kind === "compare" ? 118 : 88;
    const top = this.h - 84 - (28 + rows.length * step);
    rows.splice(view.panel.rows); // a value appears when it is spoken
    this.panel.visible = rows.length > 0;
    if (!rows.length) return null;
    const height = 28 + rows.length * step;
    const left = this.w - 490;
    this.panel.alpha = alpha;
    const g = this.panelArt.clear().roundRect(left, top, 450, height, 16).fill({ color: PANEL, alpha: 0.9 });
    this.panelTexts.forEach((t) => (t.visible = false));
    rows.forEach((row, i) => {
      const y = top + 16 + i * step;
      const [value, note] = [this.panelTexts[2 * i], this.panelTexts[2 * i + 1]];
      if (row.picked) g.roundRect(left + 10, y - 4, 430, step - 2, 12).stroke({ width: 3, color: 0xffd27a });
      write(value, row.value);
      value.style.fill = row.ink;
      write(note, row.note);
      value.position.set(left + 28, y);
      note.position.set(left + 28, y + (row.share === undefined ? 58 : 78));
      if (row.share !== undefined) this.bar(g, left + 28, y + 60, 394, 394 * row.share, 0x3f8fe6);
      value.visible = note.visible = true;
    });
    return this.panelTexts.filter((t) => t.visible).map((t) => t.text);
  }

  private drawLegend(view: View): string[] | null {
    this.legend.visible = !!view.heatmap || !!view.collapses;
    if (!this.legend.visible) return null;
    const spring = this.replay.bundle.cap[this.replay.bundle.terrain.indexOf(5)];
    const texts = view.heatmap
      ? ["Water per spring", "empty", ...[1, 2, 3, 4].map((n) => `${Math.floor(((n - 1) * spring) / 4) + 1}–${Math.floor((n * spring) / 4)} units`)]
      : ["Where residents collapsed", "no food or water on the tile", "food or water on the tile"].slice(0, view.collapses!.stocked > 0 ? 3 : 1);
    const g = this.legendArt.clear().roundRect(0, 0, 330, 58 + (texts.length - 1) * 34, 16).fill({ color: PANEL, alpha: 0.86 });
    while (this.legendTexts.length < texts.length) {
      const t = label(20, "500", INK);
      this.legendTexts.push(t);
      this.legend.addChild(t);
    }
    this.legendTexts.forEach((t, i) => {
      t.visible = i < texts.length;
      if (!t.visible) return;
      write(t, texts[i]);
      t.position.set(i ? 62 : 20, i ? 16 + i * 34 : 14);
      if (!i) return;
      const y = 29 + i * 34;
      if (view.heatmap) {
        g.poly([22, y, 36, y - 9, 50, y, 36, y + 9]).fill(HEAT[i - 1]);
        if (i === 1) g.poly([22, y, 36, y - 9, 50, y, 36, y + 9]).stroke({ width: 2, color: 0x7d8b97 });
      } else if (i === 1) g.circle(36, y, 9).fill(FALLEN.empty);
      else g.poly([36, y - 12, 48, y, 36, y + 12, 24, y]).fill(FALLEN.stocked);
    });
    this.legend.alpha = view.heatmap ?? view.collapses!.alpha;
    return texts;
  }

  private drawSubtitle(view: View) {
    this.subtitle.visible = !!view.subtitle;
    if (!view.subtitle) return;
    const lines = view.subtitle;
    const base = this.h - (this.contextual ? 128 : this.large ? 124 : 118);
    const row = this.contextual ? 70 : this.large ? 60 : 52;
    this.subtitleTexts.forEach((t, i) => {
      t.visible = i < lines.length;
      if (!t.visible) return;
      write(t, lines[i]);
      t.position.set(this.w / 2, base - (lines.length - 1 - i) * row);
    });
    const width = Math.max(...this.subtitleTexts.filter((t) => t.visible).map((t) => t.width)) + 48;
    const height = lines.length * row + 14;
    this.subtitleBack.clear().roundRect(this.w / 2 - width / 2, base + 33 - height, width, height, 14).fill({ color: 0x0b1117, alpha: 0.78 });
  }

  private drawHeadline(view: View) {
    this.headline.visible = !!view.headline;
    if (!view.headline || this.headline.label === view.headline) return;
    this.headline.removeChildren().forEach((c) => c.destroy());
    this.headline.label = view.headline;
    const words = view.headline.split(" ");
    const lines = [words.slice(0, -1).join(" "), words.slice(-1).join(" ")];
    lines.forEach((text, i) => {
      const t = new Text({ text, style: { fontFamily: FONT, fontSize: 236, fontWeight: "700", fill: i ? INK : 0x7fdcff, stroke: { color: 0x0b1117, width: 26, join: "round" } } });
      t.position.set(84, 420 + i * 250);
      this.headline.addChild(t);
    });
    const detail = sharp;
    sharp = 1; // the thumbnail is the same for both sizes
    const tag = new Tag(34, 0xf3f6f8, 0x101820, 24);
    sharp = detail;
    tag.set("COMPUTER SIMULATION");
    tag.position.set(96 + tag.width / 2, 92);
    this.headline.addChild(tag);
  }
}
