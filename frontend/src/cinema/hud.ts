/** Text, bars, chart and timeline on top of the picture. All numbers are read from the replay at the shown event. */
import { Container, Graphics, Text } from "pixi.js";
import { clothOf, shade } from "./art";
import type { Replay } from "./replay";
import type { View } from "./view";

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

function label(size: number, weight: "500" | "600" | "700" = "600", fill = INK): Text {
  return new Text({ text: "", style: { fontFamily: FONT, fontSize: size, fontWeight: weight, fill } });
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

export class Hud extends Container {
  private readonly anchored = new Container();
  private readonly tags = new Map<string, Tag>();
  private readonly fixed = new Container();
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
  private readonly subtitleTexts = [label(40, "600"), label(40, "600")];
  private readonly headline = new Container();
  shownValues: Record<string, unknown> = {};

  constructor(private readonly replay: Replay, private readonly w: number, private readonly h: number) {
    super();
    const backs = new Graphics().roundRect(40, h - 288, 390, 204, 16).fill({ color: PANEL, alpha: 0.8 }).roundRect(w - 270, 36, 230, 116, 16).fill({ color: PANEL, alpha: 0.8 });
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
    this.fixed.addChild(backs, this.disclosure, this.day, this.hour, this.lapse, this.heading, this.bars, ...this.barNames, ...this.barValues, this.carried, this.timeline);
    for (const d of [1, 10, 20, 30]) {
      const t = label(18, "500", SOFT);
      t.text = `Day ${d}`;
      t.anchor.set(0.5, 0);
      t.position.set(this.timeX((d - 0.5) * 24), h - 34);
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
    this.addChild(this.anchored, this.fixed, this.chart, this.abilities, this.stats, this.chip, this.subtitle, this.headline);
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

  private tag(key: string, size: number): Tag {
    let tag = this.tags.get(key);
    if (!tag) {
      tag = new Tag(size);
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
    write(this.day, `Day ${replay.day(view.time)}`);
    write(this.hour, `Hour ${replay.hour(view.time)}`);
    this.lapse.visible = view.speed > 5;
    if (this.lapse.visible) this.lapse.set("TIME-LAPSE");
    write(this.heading, `Resident ${hero.id.slice(4)}`);
    write(this.carried, `Carries: water ${held[1]}, food ${held[0]}`);
    this.bars.clear().circle(70, this.h - 256, 9).fill(clothOf(hero.id));
    const widths: Record<string, number> = {};
    Object.entries(FIELD).forEach(([key, f], i) => {
      const value = needs[f.index];
      write(this.barValues[i], String(value));
      const y = this.h - 219 + i * 36;
      this.bars.roundRect(150, y, 200, 12, 4).fill(shade(f.color, 0.35));
      widths[key] = 2 * value;
      if (value) this.bars.roundRect(150, y, 2 * value, 12, Math.min(4, value)).fill(f.color);
    });
    this.drawTimeline(view, seq);
    for (const tag of this.tags.values()) tag.visible = false;
    const labels: Record<string, string> = {};
    if (!view.headline)
      for (const id of new Set([hero.id, ...view.names])) {
        const p = feet(Number(id.slice(4)));
        const s = project(p.x, p.y - 44 * Math.min(2.1, Math.max(1, 1.05 / view.camera.zoom)));
        const tag = this.tag(id, view.camera.zoom < 1 ? 22 : 26);
        tag.set(id.slice(4), clothOf(id));
        tag.position.set(s.x, s.y - 18);
      }
    for (const spring of view.springs) {
      if (!spring.label) continue;
      const c = tileCentre(spring.tile);
      // On the side of the tile that faces away from the followed resident
      const above = feet(view.hero).y > c.y + 20;
      const s = project(c.x, c.y + (above ? -26 : 20));
      const tag = this.tag(`spring${spring.tile}`, 28);
      labels[spring.tile] = `${spring.label}: ${replay.stock[spring.tile].at(seq)}`;
      tag.set(labels[spring.tile], 0x46aeda);
      tag.alpha = spring.alpha;
      tag.position.set(s.x, s.y + (above ? -26 : 26));
    }
    this.drawChart(view, seq);
    this.chip.visible = !!view.chip;
    if (view.chip) {
      this.chip.set(view.chip.text);
      this.chip.alpha = view.chip.alpha;
    }
    this.abilities.visible = view.abilities > 0;
    this.abilities.alpha = view.abilities;
    this.drawStats(view, seq);
    this.drawSubtitle(view);
    this.drawHeadline(view);
    this.shownValues = {
      seq, day: this.day.text, hour: this.hour.text, name: this.heading.text, carried: this.carried.text, bars: this.barValues.map((t) => Number(t.text)), widths, labels,
      chip: view.chip && this.chip.text.text, subtitle: this.subtitle.visible ? this.subtitleTexts.filter((t) => t.visible).map((t) => t.text) : null,
      stats: this.stats.visible ? this.statTexts.map((t) => t.text) : null,
      disclosure: this.fixed.visible && this.disclosure.text.text,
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

  private drawSubtitle(view: View) {
    this.subtitle.visible = !!view.subtitle;
    if (!view.subtitle) return;
    const lines = view.subtitle;
    const base = this.h - 118;
    this.subtitleTexts.forEach((t, i) => {
      t.visible = i < lines.length;
      if (!t.visible) return;
      write(t, lines[i]);
      t.position.set(this.w / 2, base - (lines.length - 1 - i) * 52);
    });
    const width = Math.max(...this.subtitleTexts.filter((t) => t.visible).map((t) => t.width)) + 48;
    const height = lines.length * 52 + 14;
    this.subtitleBack.clear().roundRect(this.w / 2 - width / 2, base + 33 - height, width, height, 14).fill({ color: 0x0b1117, alpha: 0.78 });
  }

  private drawHeadline(view: View) {
    this.headline.visible = !!view.headline;
    if (!view.headline || this.headline.children.length) return;
    const words = view.headline.split(" ");
    const lines = [words.slice(0, -1).join(" "), words.slice(-1).join(" ")];
    lines.forEach((text, i) => {
      const t = new Text({ text, style: { fontFamily: FONT, fontSize: 236, fontWeight: "700", fill: i ? INK : 0x7fdcff, stroke: { color: 0x0b1117, width: 26, join: "round" } } });
      t.position.set(84, 420 + i * 250);
      this.headline.addChild(t);
    });
    const tag = new Tag(34, 0xf3f6f8, 0x101820, 24);
    tag.set("COMPUTER SIMULATION");
    tag.position.set(96 + tag.width / 2, 92);
    this.headline.addChild(tag);
  }
}
