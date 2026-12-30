/** The island and its residents. Every visible change here is a value read from the replay. */
import { Container, Graphics, Sprite, Texture } from "pixi.js";
import { clothOf, drawGround, drop, Figure, fromIso, house, isCast, iso, level, pick, placeArt, tileArt, TILE_H, TILE_W } from "./art";
import { clamp01 } from "./cut";
import type { Replay } from "./replay";
import type { View } from "./view";

const COLLAPSE_HOURS = 0.12;
const RESOURCE_COLOR: Record<string, number> = { water: 0x8fe3ff, food: 0xf0c95a, wood: 0xb98a5a, stone: 0xd0d3cd };
/** Where residents stand when several share a tile. The tile is data; the spot on it is staging. */
const SPOTS: [number, number][] = [[0, 3], [-29, 3], [29, 3], [-15, 13], [15, 13], [-15, -8], [15, -8]];
const spot = (i: number): [number, number] => (i < SPOTS.length ? SPOTS[i] : [Math.cos(i * 2.4) * 34, 3 + Math.sin(i * 2.4) * 15]);

export function glowTexture(inner: string, outer: string, from = 0): Texture {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 512;
  const c = canvas.getContext("2d")!;
  const gradient = c.createRadialGradient(256, 256, 256 * from, 256, 256, 256);
  gradient.addColorStop(0, inner);
  gradient.addColorStop(1, outer);
  c.fillStyle = gradient;
  c.fillRect(0, 0, 512, 512);
  return Texture.from(canvas);
}

export class World extends Container {
  readonly figures: Figure[];
  readonly offsets: [number, number][];
  readonly levels = new Map<number, number>();
  private readonly rows: Container[] = [];
  private readonly objects = new Map<number, Graphics>();
  private readonly houses: { seq: number; tile: number; art: Graphics }[] = [];
  private readonly faded: Graphics[] = [];
  private readonly glints: { art: Graphics; phase: number; rate: number }[] = [];
  private readonly marks = new Container();
  private readonly ground: Container;
  private readonly sparks = new Container();
  private readonly glows: Sprite[] = [];
  private readonly glow = glowTexture("rgba(140,225,255,0.95)", "rgba(60,170,255,0)");
  private readonly path = new Graphics();
  private readonly ring = new Graphics();
  private readonly region = new Graphics();
  private regionKey = "";
  private readonly slotCache = new Map<number, [number, number][]>();

  constructor(private readonly replay: Replay) {
    super();
    const { bundle } = replay;
    const sea = new Container();
    for (let i = 0; i < 520; i++) {
      const art = new Graphics().poly([-13, 0, 0, -2.2, 13, 0, 0, 2.2]).fill(0xbfeef2);
      art.position.set((pick(i, 21) - 0.5) * 5600, 1512 + (pick(i, 22) - 0.5) * 3000);
      const t = fromIso(art.x, art.y);
      const tile = Math.round(t.y) * bundle.size + Math.round(t.x);
      if (t.x > 0 && t.y > 0 && t.x < bundle.size && t.y < bundle.size && bundle.terrain[tile] !== 0) continue;
      this.glints.push({ art, phase: pick(i, 23) * 6.28, rate: 0.6 + pick(i, 24) });
      sea.addChild(art);
    }
    const flat = new Container();
    this.ground = drawGround(bundle.terrain, bundle.size);
    this.addChild(sea, this.ground, flat, this.region, this.ring, this.path, this.marks);
    for (let d = 0; d < 2 * bundle.size; d++) {
      const row = new Container();
      row.sortableChildren = true;
      this.rows.push(row);
      this.addChild(row);
    }
    this.addChild(this.sparks);
    bundle.terrain.forEach((terrain, tile) => {
      if (terrain < 2) return;
      const [x, y] = [tile % bundle.size, Math.floor(tile / bundle.size)];
      const g = new Graphics();
      const c = iso(x, y);
      g.position.set(c.x, c.y);
      placeArt(g, terrain, tile);
      g.zIndex = c.y - 14;
      (terrain === 5 ? flat : this.rows[x + y]).addChild(g);
      this.objects.set(tile, g);
    });
    const perTile = new Map<number, number>();
    for (const [seq, , tile] of replay.shelters) {
      const n = perTile.get(tile) ?? 0;
      perTile.set(tile, n + 1);
      const [x, y] = [tile % bundle.size, Math.floor(tile / bundle.size)];
      const c = iso(x, y);
      const art = house();
      art.position.set(c.x + (n % 2 ? 23 : -23), c.y - 9 + Math.floor(n / 2) * 9);
      art.zIndex = c.y - 10 + n;
      this.rows[x + y].addChild(art);
      this.houses.push({ seq, tile, art });
    }
    this.figures = bundle.npcs.map((n) => new Figure(n.id));
    this.offsets = bundle.npcs.map(() => [0, 0]);
  }

  /** Spot of every resident after a tick: the followed resident first, then by ID. */
  private slots(tick: number, hero: number): [number, number][] {
    const key = tick * 1000 + hero;
    let found = this.slotCache.get(key);
    if (!found) {
      const seen = new Map<string, number>();
      found = [];
      const order = [hero, ...this.figures.keys()].filter((n, i) => i === 0 || n !== hero);
      for (const npc of order) {
        const place = this.replay.tileAt(npc, tick).join();
        const i = seen.get(place) ?? 0;
        seen.set(place, i + 1);
        found[npc] = spot(i);
      }
      if (this.slotCache.size > 64) this.slotCache.clear();
      this.slotCache.set(key, found);
    }
    return found;
  }

  private posture(npc: number, time: number, seq: number): number {
    const health = this.replay.needs[npc].at(seq)[0];
    const tick = this.replay.tick(time);
    const before = this.replay.needs[npc].at(tick > 1 ? this.replay.bundle.ticks[tick - 2].last_seq : 0)[0];
    if (health === 0) return before === 0 ? 1 : clamp01((time - (tick - 1) - this.replay.bundle.phases[0]) / COLLAPSE_HOURS);
    if (before > 0) return 0;
    const done = this.replay.eventTime(this.replay.action(npc, time)!.seq);
    return 1 - clamp01((time - done) / (tick - done));
  }

  /** Leave out what lies wholly outside the frame. Margins are larger than any drawing, so the picture stays the same. */
  private skipOutside(view: View, scale: number) {
    const { x, y, zoom } = view.camera;
    const [w, h] = [960 / zoom + 110, 640 / zoom + 110];
    const inside = (o: { x: number; y: number }, extra = 0) => Math.abs(o.x - x) < w + extra && Math.abs(o.y - y) < h + extra;
    for (const g of this.objects.values()) g.visible = inside(g);
    for (const { art } of this.houses) art.visible &&= inside(art);
    for (const figure of this.figures) figure.visible = inside(figure, 60 * scale);
    for (const row of this.ground.children) if (row.label && row.y === 0) row.visible = Math.abs(Number(row.label) - y) < h;
  }

  /** Trees and houses standing in front of a named resident become transparent in close-ups. */
  private reveal(view: View) {
    for (const g of this.faded) g.alpha = 1;
    this.faded.length = 0;
    if (view.camera.zoom < 1.5) return;
    const { size } = this.replay.bundle;
    for (const id of new Set([bundleId(this.replay, view.hero), ...view.names])) {
      const npc = Number(id.slice(4));
      const feet = this.feet(npc);
      const place = this.replay.place(npc, view.time);
      const [cx, cy] = [Math.round(place.x), Math.round(place.y)];
      for (let y = cy - 1; y <= cy + 2; y++)
        for (let x = cx - 1; x <= cx + 2; x++)
          for (const g of [this.objects.get(y * size + x), ...this.houses.filter((h) => h.tile === y * size + x).map((h) => h.art)]) {
            const terrain = this.replay.bundle.terrain[y * size + x];
            if (!g || terrain === 5 && g === this.objects.get(y * size + x)) continue;
            const inFront = x + y > cx + cy || (x + y === cx + cy && g.zIndex > feet.y);
            if (inFront && Math.abs(g.x - feet.x) < 58 && g.y - feet.y < 62) {
              g.alpha = 0.28;
              this.faded.push(g);
            }
          }
    }
  }

  /** World position of a resident's feet, as drawn. */
  feet(npc: number) {
    return { x: this.figures[npc].x, y: this.figures[npc].y };
  }

  draw(view: View, seq: number) {
    const { replay } = this;
    const { bundle } = replay;
    const zoom = view.camera.zoom;
    for (const [tile, g] of this.objects) {
      const now = level(bundle.terrain[tile], replay.stock[tile].at(seq), bundle.cap[tile]);
      if (this.levels.get(tile) !== now) {
        g.context = tileArt(bundle.terrain[tile], tile, now);
        this.levels.set(tile, now);
      }
    }
    for (const { seq: built, art } of this.houses) art.visible = built <= seq;
    for (const { art, phase, rate } of this.glints) art.alpha = 0.08 + 0.3 * Math.max(0, Math.sin(view.seconds * rate + phase)) ** 3;

    const tick = replay.tick(view.time);
    const [from, to] = [this.slots(view.time <= 0 ? 0 : tick - 1, view.hero), this.slots(view.time <= 0 ? 0 : tick, view.hero)];
    const scale = Math.min(2.1, Math.max(1, 1.05 / zoom));
    this.figures.forEach((figure, npc) => {
      const place = replay.place(npc, view.time);
      const u = replay.progress(npc, view.time);
      const offset = this.offsets[npc];
      for (const k of [0, 1] as const) offset[k] = from[npc][k] + (to[npc][k] - from[npc][k]) * u;
      const c = iso(place.x, place.y);
      figure.position.set(c.x + offset[0], c.y + offset[1]);
      figure.zIndex = figure.y;
      const row = this.rows[Math.round(place.x + place.y)];
      if (figure.parent !== row) row.addChild(figure);
      figure.pose(this.posture(npc, view.time, seq), place.walking && view.speed < 12, view.seconds * 9 + npc, scale * (npc === view.hero && zoom < 1 ? 1.25 : 1));
    });
    this.skipOutside(view, scale);
    this.reveal(view);
    this.drawRing(view, scale);
    this.drawPath(view, seq);
    this.drawGlows(view, seq);
    this.drawRegion(view);
    this.drawEffects(view, seq);
  }

  private drawRing(view: View, scale: number) {
    this.ring.clear();
    for (const id of new Set([bundleId(this.replay, view.hero), ...view.names])) {
      if (!isCast(id) && Number(id.slice(4)) !== view.hero) continue;
      const { x, y } = this.feet(Number(id.slice(4)));
      const pulse = view.camera.zoom < 1.2 ? 1.5 + 0.25 * Math.sin(view.seconds * 4) : 1;
      this.ring.ellipse(x, y + 1, 17 * scale * pulse, 8.5 * scale * pulse).stroke({ width: 2 * Math.max(0.6, scale * 0.8), color: clothOf(id), alpha: 0.95 });
    }
  }

  private drawPath(view: View, seq: number) {
    this.path.clear();
    const goal = view.goal ? this.goal(view) : null;
    if (goal === null || this.replay.stock[goal].at(seq) === 0) return;
    const a = this.feet(view.hero);
    const b = iso(goal % this.replay.bundle.size, Math.floor(goal / this.replay.bundle.size));
    const length = Math.hypot(b.x - a.x, b.y - a.y);
    for (let s = 16 + ((view.seconds * 26) % 13); s < length - 26; s += 13) {
      const u = s / length;
      this.path.ellipse(a.x + (b.x - a.x) * u, a.y + (b.y - a.y) * u, 3.2, 1.8).fill({ color: 0xfff3c4, alpha: 0.95 });
    }
  }

  /** The tile the followed resident is walking to: the goal stored in its latest MOVE. */
  goal(view: View): number | null {
    for (let tick = this.replay.tick(view.time); tick > 0; tick--) {
      const action = this.replay.action(view.hero, tick)!;
      if (action.type === "MOVE") return action.tile;
      if (action.type === "GATHER") return null;
    }
    return null;
  }

  private sprite(i: number): Sprite {
    while (this.glows.length <= i) {
      const s = new Sprite(this.glow);
      s.anchor.set(0.5);
      s.blendMode = "add";
      this.glows.push(s);
      this.marks.addChild(s);
    }
    return this.glows[i];
  }

  private drawGlows(view: View, seq: number) {
    const { size, terrain } = this.replay.bundle;
    let used = 0;
    const put = (tile: number, width: number, alpha: number) => {
      const s = this.sprite(used++);
      const c = iso(tile % size, Math.floor(tile / size));
      s.visible = true;
      s.position.set(c.x, c.y);
      s.setSize(width, width / 2);
      s.alpha = alpha;
    };
    const beat = 0.85 + 0.15 * Math.sin(view.seconds * 3);
    for (const spring of view.springs) if (this.replay.stock[spring.tile].at(seq) > 0) put(spring.tile, 150, 0.6 * spring.alpha * beat);
    if (view.waterLeft)
      terrain.forEach((t, tile) => {
        const stock = t === 5 ? this.replay.stock[tile].at(seq) : 0;
        if (stock > 0) put(tile, 44 + 17 * Math.sqrt(stock), view.waterLeft!.alpha * (0.3 + 0.014 * stock));
      });
    for (let i = used; i < this.glows.length; i++) this.glows[i].visible = false;
  }

  private drawRegion(view: View) {
    const near = view.waterLeft?.near ?? 0;
    this.region.visible = near > 0;
    if (!near) return;
    this.region.alpha = near;
    const [x, y] = this.replay.tileAt(view.hero, this.replay.tick(view.time));
    const key = `${x},${y},${view.waterLeft!.steps}`;
    if (key === this.regionKey) return;
    this.regionKey = key;
    const { size } = this.replay.bundle;
    const tiles = this.replay.within(x, y, view.waterLeft!.steps);
    this.region.clear();
    const [w, h] = [TILE_W / 2, TILE_H / 2];
    for (const tile of tiles) {
      const c = iso(tile % size, Math.floor(tile / size));
      this.region.poly([c.x, c.y - h, c.x + w, c.y, c.x, c.y + h, c.x - w, c.y]).fill({ color: 0x0a1420, alpha: 0.45 });
    }
    for (const tile of tiles) {
      const c = iso(tile % size, Math.floor(tile / size));
      const edges: [number, number[]][] = [[-size, [c.x, c.y - h, c.x + w, c.y]], [1, [c.x + w, c.y, c.x, c.y + h]], [size, [c.x, c.y + h, c.x - w, c.y]], [-1, [c.x - w, c.y, c.x, c.y - h]]];
      for (const [step, [ax, ay, bx, by]] of edges) if (!tiles.has(tile + step)) this.region.moveTo(ax, ay).lineTo(bx, by).stroke({ width: 4, color: 0xffb37a, cap: "round" });
    }
  }

  private drawEffects(view: View, seq: number) {
    for (const old of this.sparks.removeChildren()) old.destroy();
    if (view.camera.zoom < 1.5) return;
    const { size } = this.replay.bundle;
    // The last units of a marked spring are shown one by one.
    for (const { tile, alpha } of view.springs) {
      const stock = this.replay.stock[tile].at(seq);
      const c = iso(tile % size, Math.floor(tile / size));
      if (stock <= 3)
        for (let i = 0; i < stock; i++) {
          const halo = new Sprite(this.glow);
          const x = c.x + 26 - i * 12;
          const y = c.y - 9 + Math.sin(view.seconds * 2.4 + i) * 1.2;
          halo.anchor.set(0.5);
          halo.position.set(x, y - 2);
          halo.setSize(34, 34);
          halo.alpha = 0.8 * alpha;
          const d = drop(5.5);
          d.position.set(x, y);
          d.alpha = alpha;
          this.sparks.addChild(halo, d);
        }
    }
    if (view.speed > 6) return;
    const put = (color: number, x: number, y: number, alpha: number) => {
      const d = drop(6.5, color);
      d.position.set(x, y);
      d.alpha = alpha;
      this.sparks.addChild(d);
    };
    for (const action of this.replay.actions(view.time)) {
      const since = view.time - this.replay.eventTime(action.seq);
      const { x, y } = this.feet(action.npc);
      if (action.type === "GATHER" && action.ok && since >= 0 && since < 0.3) put(RESOURCE_COLOR[action.resource!], x, y - 14 - 90 * since, 1 - since / 0.3);
      if (action.seq === view.gift && since >= -0.25 && since < 0.2) {
        const u = clamp01(1 + since / 0.25); // arrives exactly when the event happens
        const end = this.feet(action.target!);
        put(RESOURCE_COLOR[action.resource!], x + (end.x + 8 - x) * u, y - 22 + (end.y + 8 - y) * u - Math.sin(u * Math.PI) * 14, clamp01((0.2 - since) / 0.1));
      }
    }
  }
}

const bundleId = (replay: Replay, npc: number) => replay.bundle.npcs[npc].id;
