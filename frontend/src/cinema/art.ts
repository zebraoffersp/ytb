/** Original artwork, drawn from code. No image, model or sprite file is loaded. */
import { Container, Graphics, GraphicsContext } from "pixi.js";
import series from "../../../production/series.json";

export const TILE_W = 96;
export const TILE_H = 48;
const S = 0.25; // shapes are drawn four times larger, so curves stay smooth in close-ups

/** Tile coordinates to world pixels. The map is seen from one fixed, isometric direction. */
export const iso = (x: number, y: number) => ({ x: ((x - y) * TILE_W) / 2, y: ((x + y) * TILE_H) / 2 });
export const fromIso = (px: number, py: number) => ({ x: px / TILE_W + py / TILE_H, y: py / TILE_H - px / TILE_W });

/** Repeatable variety: the same tile or resident always looks the same. */
export function pick(seed: number, salt: number): number {
  let h = Math.imul(seed + 1, 0x9e3779b1) ^ Math.imul(salt + 7, 0x85ebca6b);
  h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d);
  h = Math.imul(h ^ (h >>> 12), 0x297a2d39);
  return ((h ^ (h >>> 15)) >>> 0) / 4294967296;
}

export function shade(color: number, factor: number): number {
  const part = (shift: number) => Math.min(255, Math.round(((color >> shift) & 255) * factor)) << shift;
  return part(16) | part(8) | part(0);
}

const LAND = [0, 0x8fae5d, 0x6f9650, 0x9a9a86, 0xa98a55, 0x86ab62];

export function drawGround(terrain: number[], size: number): Container {
  const layer = new Container();
  const land = (x: number, y: number) => x >= 0 && y >= 0 && x < size && y < size && terrain[y * size + x] !== 0;
  const shallows = new Graphics();
  for (let y = 0; y < size; y++)
    for (let x = 0; x < size; x++) {
      if (land(x, y)) continue;
      let near = 9;
      for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) if (land(x + dx, y + dy)) near = Math.min(near, Math.abs(dx) + Math.abs(dy));
      if (near > 3) continue;
      const c = iso(x, y);
      shallows.poly([c.x, c.y - 25, c.x + 49, c.y, c.x, c.y + 25, c.x - 49, c.y]).fill({ color: near === 1 ? 0x4fb3b0 : 0x2f8f9c, alpha: near === 1 ? 0.6 : near === 2 ? 0.4 : 0.2 });
    }
  shallows.y = 16;
  layer.addChild(shallows);
  for (let d = 0; d < 2 * size - 1; d++) {
    const row = new Graphics();
    row.label = String(d * (TILE_H / 2)); // height of this row on the map, for skipping rows outside the frame
    for (let x = Math.max(0, d - size + 1); x <= Math.min(d, size - 1); x++) {
      const y = d - x;
      if (!land(x, y)) continue;
      const tile = y * size + x;
      const { x: cx, y: cy } = iso(x, y);
      const base = shade(LAND[terrain[tile]], 0.95 + 0.1 * pick(tile, 1));
      if (!land(x, y + 1)) row.poly([cx - 48, cy, cx, cy + 24, cx, cy + 42, cx - 48, cy + 18]).fill(0xb79b6c).poly([cx - 48, cy, cx, cy + 24, cx, cy + 30, cx - 48, cy + 6]).fill(shade(base, 0.8));
      if (!land(x + 1, y)) row.poly([cx + 48, cy, cx, cy + 24, cx, cy + 42, cx + 48, cy + 18]).fill(0x8d7550).poly([cx + 48, cy, cx, cy + 24, cx, cy + 30, cx + 48, cy + 6]).fill(shade(base, 0.62));
      // Two facets per tile, split along either diagonal
      if (pick(tile, 2) < 0.5) row.poly([cx, cy - 24.5, cx + 48.5, cy, cx - 48.5, cy]).fill(shade(base, 1.04)).poly([cx - 48.5, cy, cx + 48.5, cy, cx, cy + 24.5]).fill(base);
      else row.poly([cx, cy - 24.5, cx, cy + 24.5, cx - 48.5, cy]).fill(shade(base, 1.03)).poly([cx, cy - 24.5, cx + 48.5, cy, cx, cy + 24.5]).fill(shade(base, 0.97));
    }
    layer.addChild(row);
  }
  return layer;
}

const context = (draw: (g: GraphicsContext) => void) => {
  const g = new GraphicsContext();
  draw(g);
  return g;
};

function pine(g: GraphicsContext, x: number, y: number, h: number, tone: number) {
  g.ellipse(x + 14, y, h * 0.32, h * 0.13).fill({ color: 0x16240f, alpha: 0.28 });
  g.rect(x - 7, y - h * 0.18, 14, h * 0.2).fill(0x6b4a2f);
  for (let i = 0; i < 3; i++) {
    const base = y - h * (0.12 + 0.25 * i);
    const top = base - h * 0.42;
    const w = h * (0.3 - 0.065 * i);
    g.poly([x - w, base, x, base + w * 0.28, x, top]).fill(shade(tone, 1.12 + 0.08 * i));
    g.poly([x, base + w * 0.28, x + w, base, x, top]).fill(shade(tone, 0.76 + 0.07 * i));
  }
}

function stump(g: GraphicsContext, x: number, y: number) {
  g.ellipse(x + 6, y + 2, 24, 10).fill({ color: 0x16240f, alpha: 0.25 });
  g.rect(x - 12, y - 14, 24, 14).fill(0x6b4a2f).ellipse(x, y - 14, 12, 6).fill(0xc79c68);
}

function rock(g: GraphicsContext, x: number, y: number, s: number) {
  g.ellipse(x + s * 0.2, y, s * 1.1, s * 0.4).fill({ color: 0x20242a, alpha: 0.28 });
  g.poly([x - s, y, x - s * 0.7, y - s * 0.7, x - s * 0.05, y - s, x, y + s * 0.2]).fill(0xc4c7c2);
  g.poly([x, y + s * 0.2, x - s * 0.05, y - s, x + s * 0.65, y - s * 0.6, x + s, y]).fill(0x868c8f);
  g.poly([x - s * 0.7, y - s * 0.7, x - s * 0.05, y - s, x + s * 0.65, y - s * 0.6, x, y - s * 0.5]).fill(0xdadcd5);
}

const TREES = [
  [[-60, -26, 150], [42, -44, 176], [100, 4, 120]],
  [[-84, 0, 128], [-6, -56, 182], [78, -14, 140]],
  [[-36, -46, 172], [60, -34, 132]],
] as const;
const treeArt = TREES.map((set, i) => context((g) => set.forEach(([x, y, h]) => pine(g, x, y, h, [0x3f7a4b, 0x477f45, 0x356e4d][i]))));
const stumpArt = TREES.map((set) => context((g) => set.forEach(([x, y]) => stump(g, x, y))));
const rockArt = [3, 2, 1].map((n) => context((g) => ([[-46, -22, 46], [44, -34, 34], [66, 14, 22]] as const).slice(0, n).forEach(([x, y, s]) => rock(g, x, y, s))));
const pebbleArt = context((g) => ([[-46, -10], [20, -30], [60, 6], [-4, 20]] as const).forEach(([x, y]) => rock(g, x, y, 9)));

const soil = (g: GraphicsContext) => {
  for (let i = -2; i <= 2; i++) g.poly([i * 30 - 78, i * 15 + 34, i * 30 + 72, i * 15 - 41, i * 30 + 84, i * 15 - 35, i * 30 - 66, i * 15 + 40]).fill({ color: 0x7a5d37, alpha: 0.75 });
};
/** One tuft per started sixth of the tile's capacity; bare furrows mean no food. */
const cropArt = Array.from({ length: 7 }, (_, tufts) =>
  context((g) => {
    soil(g);
    for (let i = 0; i < tufts; i++) {
      const x = (i % 3) * 52 - 52 + (i > 2 ? 26 : -20);
      const y = i > 2 ? 26 : -20;
      g.ellipse(x + 4, y + 2, 20, 8).fill({ color: 0x2a2410, alpha: 0.25 });
      for (const [dx, h, c] of [[-13, 40, 0xc99a2e], [13, 42, 0xd9ab3c], [0, 54, 0xf0c95a]]) g.poly([x + dx - 6, y, x + dx + 6, y, x + dx + dx * 0.4, y - h]).fill(c);
    }
  }),
);

const basin = (g: GraphicsContext, floor: number) => {
  g.ellipse(0, 0, 118, 62).fill(0x5f7d45).ellipse(0, 3, 102, 52).fill(floor);
};
const stones = (g: GraphicsContext, front: boolean) => {
  for (let i = 0; i < 12; i++) {
    const a = (i / 12) * Math.PI * 2 + 0.2;
    if (Math.sin(a) > 0 !== front) continue;
    const s = 11 + 6 * pick(i, 3);
    rock(g, Math.cos(a) * 110, Math.sin(a) * 56, s);
  }
};
/** Water surface by stock: 0 empty, 1 last unit, then up to a full basin. */
export function springLevel(stock: number, cap: number): number {
  return stock <= 0 ? 0 : stock === 1 ? 1 : 1 + Math.ceil((4 * stock) / cap);
}
const springArt = Array.from({ length: 6 }, (_, level) =>
  context((g) => {
    basin(g, level ? 0x6d6246 : 0x8b7650);
    if (level === 0) for (const [a, b, c, d] of [[-60, -8, -20, 8], [-20, 8, 24, -6], [24, -6, 66, 10], [-20, 8, -28, 30], [24, -6, 18, -30]]) g.moveTo(a, b).lineTo(c, d).stroke({ width: 4, color: 0x5d4c30 });
    else {
      const r = [0, 0.42, 0.62, 0.76, 0.88, 1][level];
      g.ellipse(0, 4, 100 * r, 50 * r).fill(0x2b87b5).ellipse(0, 6, 84 * r, 40 * r).fill(0x46aeda);
      g.ellipse(-26 * r, -12 * r, 30 * r, 8 * r).fill({ color: 0xd6f4ff, alpha: 0.65 });
    }
    stones(g, false);
    stones(g, true);
  }),
);

export const cropLevel = (stock: number, cap: number) => Math.ceil((6 * stock) / cap);

/** What the tile looks like with this stock. The same function is recomputed by backend/cinema/verify.py. */
export function level(terrain: number, stock: number, cap: number): number {
  if (terrain === 5) return springLevel(stock, cap);
  if (terrain === 4) return cropLevel(stock, cap);
  return stock > 0 ? 1 : 0;
}

export function tileArt(terrain: number, tile: number, lvl: number): GraphicsContext {
  const variant = Math.floor(pick(tile, 4) * 3);
  if (terrain === 5) return springArt[lvl];
  if (terrain === 4) return cropArt[lvl];
  if (terrain === 3) return lvl ? rockArt[variant] : pebbleArt;
  return (lvl ? treeArt : stumpArt)[variant];
}

export function placeArt(g: Graphics, terrain: number, tile: number) {
  g.scale.set(terrain === 2 && pick(tile, 6) < 0.5 ? -S : S, S);
}

const houseArt = context((g) => {
  g.ellipse(24, 8, 120, 46).fill({ color: 0x16240f, alpha: 0.28 });
  g.poly([-84, -20, 0, 22, 0, -62, -84, -104]).fill(0xe6d2ab).poly([0, 22, 84, -20, 84, -104, 0, -62]).fill(0xb9996d);
  g.poly([-84, -104, 0, -62, 0, -62, -42, -160]).fill(0xe6d2ab);
  g.poly([-98, -100, -44, -174, 42, -130, 0, -50]).fill(0x6f879c).poly([0, -50, 42, -130, 98, -102, 96, -92]).fill(0x4b6076);
  g.poly([26, 9, 54, -5, 54, -62, 26, -48]).fill(0x5a3b26).poly([-58, -42, -30, -28, -30, -56, -58, -70]).fill(0x46647a);
});

export function house(): Graphics {
  const g = new Graphics(houseArt);
  g.scale.set(S * 0.8);
  return g;
}

// Residents. The cast of the episode has fixed colours; everybody else gets a quieter one from the ID.
let cast: Record<string, number> = {};
export function useCast(colours: Record<string, string> = series.cast_colours) {
  cast = Object.fromEntries(Object.entries(colours).map(([id, colour]) => [id, parseInt(colour.slice(1), 16)]));
}
const CLOTH = [0x6f8aa3, 0x8d7f9c, 0x7f9a7a, 0xa58a72, 0x9a7272, 0x6f9a99, 0x8a8a6a, 0x7b7fae];
const SKIN = [0xf2cfae, 0xe0ac84, 0xc68a5e, 0x9a6240, 0x6f4529];
const HAIR = [0x2b2320, 0x4a3022, 0x7a4d2a, 0xb98a4a, 0x8b8a88, 0x30303a];

export const clothOf = (id: string) => cast[id] ?? CLOTH[Math.floor(pick(Number(id.slice(4)), 11) * CLOTH.length)];
export const isCast = (id: string) => id in cast;

export class Figure extends Container {
  readonly npcId: string;
  private readonly body = new Container();
  private readonly legs: Graphics[] = [];
  private readonly shadow = new Graphics().ellipse(0, 0, 40, 18).fill({ color: 0x0d1a12, alpha: 0.35 });
  lying = false;

  constructor(id: string) {
    super();
    this.npcId = id;
    const n = Number(id.slice(4));
    const cloth = clothOf(id);
    const skin = SKIN[Math.floor(pick(n, 12) * SKIN.length)];
    const hair = HAIR[Math.floor(pick(n, 13) * HAIR.length)];
    const style = Math.floor(pick(n, 14) * 3);
    for (const x of [-10, 10]) {
      const leg = new Graphics().roundRect(-7, 0, 14, 40, 6).fill(shade(cloth, 0.45));
      leg.position.set(x, -40);
      this.legs.push(leg);
    }
    const torso = new Graphics()
      .roundRect(-32, -92, 12, 44, 6).fill(shade(cloth, 0.95))
      .roundRect(20, -92, 12, 44, 6).fill(shade(cloth, 0.62))
      .poly([-19, -98, 0, -102, 0, -30, -26, -34]).fill(shade(cloth, 1.08))
      .poly([0, -102, 19, -98, 26, -34, 0, -30]).fill(shade(cloth, 0.78))
      .rect(-25, -52, 50, 7).fill(shade(cloth, 0.5))
      .rect(-8, -106, 16, 12).fill(shade(skin, 0.85))
      .circle(0, -118, 20).fill(skin)
      .ellipse(9, -116, 11, 17).fill({ color: 0x000000, alpha: 0.1 }); // no face, because the simulation has no emotions
    if (style === 0) torso.poly([-21, -120, -17, -138, 0, -146, 17, -138, 21, -120, 0, -130]).fill(hair);
    else if (style === 1) torso.poly([-22, -108, -20, -136, 0, -145, 20, -136, 22, -108, 15, -126, -15, -126]).fill(hair);
    else torso.ellipse(0, -132, 31, 9).fill(shade(hair, 1.5)).poly([-17, -133, -11, -156, 11, -156, 17, -133]).fill(shade(hair, 1.7));
    this.body.addChild(...this.legs, torso);
    this.addChild(this.shadow, this.body);
  }

  /** `down` runs from 0 (upright) to 1 (lying). `stride` moves the legs; it has no meaning beyond walking. */
  pose(down: number, walking: boolean, stride: number, scale: number) {
    this.lying = down >= 0.5;
    const swing = walking ? Math.sin(stride) * 0.5 : 0;
    this.legs[0].rotation = swing;
    this.legs[1].rotation = -swing;
    this.body.rotation = -1.42 * down;
    this.body.position.set(66 * down, (walking ? -Math.abs(Math.sin(stride)) * 5 : 0) + 6 * down);
    this.shadow.scale.set(1 + 1.0 * down, 1);
    this.scale.set(S * scale);
  }
}

export const drop = (size: number, color = 0x8fe3ff) =>
  new Graphics().poly([0, -size * 1.35, size * 0.72, -size * 0.2, 0, size * 0.2, -size * 0.72, -size * 0.2]).fill(color).circle(0, 0, size * 0.78).fill(color).circle(-size * 0.25, -size * 0.1, size * 0.2).fill(0xffffff);
