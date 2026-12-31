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

/** Mixes two colours; `u` is the share of the second. */
export function blend(a: number, b: number, u: number): number {
  const part = (shift: number) => Math.round(((a >> shift) & 255) * (1 - u) + ((b >> shift) & 255) * u) << shift;
  return part(16) | part(8) | part(0);
}

const GRASS = 0x7fb35f;
/** Floor under forest, quarry and field, lying on one meadow. Meadow and springs have none. Index: code of the terrain. */
const FLOOR = [0, 0, 0x5f9651, 0xa3a898, 0xb7965c, 0];

/** Slow change of tone over several tiles, so that the meadow has no visible tiles. */
function drift(x: number, y: number, cell: number, salt: number): number {
  const [gx, gy] = [Math.floor(x / cell), Math.floor(y / cell)];
  const ease = (u: number) => u * u * (3 - 2 * u);
  const [u, v] = [ease(x / cell - gx), ease(y / cell - gy)];
  const at = (a: number, b: number) => pick((b + 9) * 131 + a + 9, salt);
  return (at(gx, gy) * (1 - u) + at(gx + 1, gy) * u) * (1 - v) + (at(gx, gy + 1) * (1 - u) + at(gx + 1, gy + 1) * u) * v;
}

/** The ground is drawn in pieces, so that those outside the frame can be left out. `reach`: nothing of the piece lies further from its middle. */
export type Piece = { art: Graphics; x: number; y: number; reach: [number, number] };
const PART = 6; // tiles of one row in a piece

/** Outlines of the land in the sea: along the cliffs at their foot, elsewhere at the edge of the meadow. Clockwise, one closed line for each coast. */
function coastlines(land: (x: number, y: number) => boolean, size: number): number[][] {
  const next = new Map<string, [number, number, number][]>(); // from a corner of the map to the following one, and the drop of that edge
  const add = (ax: number, ay: number, bx: number, by: number, drop: number) => next.set(`${ax},${ay}`, [...(next.get(`${ax},${ay}`) ?? []), [bx, by, drop]]);
  for (let y = 0; y < size; y++)
    for (let x = 0; x < size; x++) {
      if (!land(x, y)) continue;
      if (!land(x, y - 1)) add(x, y, x + 1, y, 0);
      if (!land(x + 1, y)) add(x + 1, y, x + 1, y + 1, 44);
      if (!land(x, y + 1)) add(x + 1, y + 1, x, y + 1, 44);
      if (!land(x - 1, y)) add(x, y + 1, x, y, 0);
    }
  const lines: number[][] = [];
  for (const start of next.keys()) {
    const line: number[] = [];
    for (let at = start; next.get(at)?.length; ) {
      const [ax, ay] = at.split(",").map(Number);
      const [bx, by, drop] = next.get(at)!.pop()!;
      const [a, b] = [iso(ax - 0.5, ay - 0.5), iso(bx - 0.5, by - 0.5)];
      line.push(a.x, a.y + drop, b.x, b.y + drop);
      at = `${bx},${by}`;
    }
    if (line.length) lines.push(line);
  }
  return lines;
}

/** Sea floor around the island: smooth bands from deep to shallow, a thin line of foam, and the shadow of the cliffs. All opaque, so that overlaps leave no pattern. */
function drawShore(coast: number[][]): Container {
  const layer = new Container();
  const band = (grow: number, color: number, dx = 0, dy = 0) => {
    const g = new Graphics();
    for (const flat of coast) {
      const line = flat.flatMap((v, i) => (i % 2 || (v === flat[(i + 2) % flat.length] && flat[i + 1] === flat[(i + 3) % flat.length]) ? [] : [[v + dx, flat[i + 1] + dy]]));
      const away = line.map(([x, y], i) => {
        const [u, v] = [line[(i + 1) % line.length][0] - x, line[(i + 1) % line.length][1] - y];
        const long = Math.hypot(u, v);
        return [v / long, -u / long]; // towards the sea, at a right angle to the edge
      });
      line.forEach(([x, y], i) => {
        const [bx, by] = line[(i + 1) % line.length];
        const [p, q] = [away[(i + line.length - 1) % line.length], away[i]];
        g.poly([x - 3 * q[0], y - 3 * q[1], x + grow * q[0], y + grow * q[1], bx + grow * q[0], by + grow * q[1], bx - 3 * q[0], by - 3 * q[1]]).fill(color);
        const turn = Math.atan2(p[0] * q[1] - p[1] * q[0], p[0] * q[0] + p[1] * q[1]);
        if (turn <= 0.01) return;
        const corner = [x, y];
        const from = Math.atan2(p[1], p[0]);
        for (let k = 0; k <= 8; k++) corner.push(x + grow * Math.cos(from + (turn * k) / 8), y + grow * Math.sin(from + (turn * k) / 8));
        g.poly(corner).fill(color);
      });
    }
    layer.addChild(g);
  };
  const [steps, deep, middle, shallow] = [14, 0x165d75, 0x2a8497, 0x5cbab5];
  for (let i = 0; i < steps; i++) {
    const u = i / (steps - 1);
    band(8 + 92 * (1 - u) ** 1.4, u < 0.55 ? blend(deep, middle, u / 0.55) : blend(middle, shallow, (u - 0.55) / 0.45));
  }
  band(6, 0xd9f3ee);
  band(4.4, 0x6cc6bd);
  band(2, 0x3f9496, 1.5, 1); // the cliffs keep the sun, from the upper left, off this water
  return layer;
}

export function drawGround(terrain: number[], size: number, pieces: Piece[]): Container {
  const layer = new Container();
  const kind = (x: number, y: number) => (x >= 0 && y >= 0 && x < size && y < size ? terrain[y * size + x] : 0);
  const land = (x: number, y: number) => kind(x, y) !== 0;
  layer.addChild(drawShore(coastlines(land, size)));

  /** Outline of a floor: round where the meadow begins, wide where the same terrain goes on, and never over the edge of the island. */
  const outline = (x: number, y: number, grow: number): number[] => {
    const tile = y * size + x;
    const c = iso(x, y);
    const points: number[] = [];
    for (let i = 0; i < 28; i++) {
      const a = (i / 28) * Math.PI * 2;
      const [cos, sin] = [Math.cos(a), Math.sin(a)];
      const beside = cos > 0 ? (sin > 0 ? kind(x + 1, y) : kind(x, y - 1)) : sin > 0 ? kind(x, y + 1) : kind(x - 1, y);
      const edge = 1 / (Math.abs(cos) + Math.abs(sin));
      const wave = 0.05 * Math.sin(3 * a + 6.28 * pick(tile, 31)) + 0.035 * Math.sin(5 * a + 6.28 * pick(tile, 32));
      let r = 0.83 + wave + grow;
      if (beside === terrain[tile]) r = Math.max(r, edge * 1.12 + grow);
      if (beside === 0) r = Math.min(r, edge * 0.94);
      points.push(c.x + 48 * r * cos, c.y + 24 * r * sin);
    }
    return points;
  };
  const [rims, floors] = [[] as Graphics[], [] as Graphics[]];
  for (let d = 0; d < 2 * size - 1; d++) {
    let [row, rim, floor] = [new Graphics(), new Graphics(), new Graphics()];
    const first = Math.max(0, d - size + 1);
    for (let x = first; x <= Math.min(d, size - 1); x++) {
      const y = d - x;
      if ((x - first) % PART === 0) {
        [row, rim, floor] = [new Graphics(), new Graphics(), new Graphics()];
        layer.addChild(row);
        rims.push(rim);
        floors.push(floor);
        for (const art of [row, rim, floor]) pieces.push({ art, ...rowPart(x, y) });
      }
      if (!land(x, y)) continue;
      const tile = y * size + x;
      const { x: cx, y: cy } = iso(x, y);
      const tone = 0.93 + 0.13 * drift(x, y, 7, 41) + 0.05 * drift(x, y, 3, 42);
      const grass = shade(blend(GRASS, 0x93b75c, 0.55 * drift(x, y, 9, 43)), tone);
      // Cliffs in layers, lit from the upper left: turf, earth, stone, and the wet foot
      const cliff = (side: 1 | -1, light: number) => {
        const face = (from: number, to: number, color: number) => row.poly([cx + 48 * side, cy + from, cx, cy + 24 + from, cx, cy + 24 + to, cx + 48 * side, cy + to]).fill(shade(color, light));
        face(0, 44, 0xb08f63);
        face(22, 44, 0x93785a);
        face(23, 25, 0xc9ab7c);
        face(36, 44, 0x6a5a4a);
        face(0, 6, shade(GRASS, 0.86));
        face(6, 8.5, 0x7d6445);
      };
      if (!land(x, y + 1)) cliff(-1, 1);
      if (!land(x + 1, y)) cliff(1, 0.72);
      row.poly([cx, cy - 24.6, cx + 48.8, cy, cx, cy + 24.6, cx - 48.8, cy]).fill(grass);
      if (!land(x, y + 1)) row.moveTo(cx - 48, cy).lineTo(cx, cy + 24).stroke({ width: 1.2, color: 0xe4f2b8, alpha: 0.55 });
      const base = FLOOR[terrain[tile]];
      if (!base) continue;
      rim.poly(outline(x, y, 0.07)).fill(shade(blend(grass, base, 0.35), 0.86));
      floor.poly(outline(x, y, 0)).fill(shade(base, tone));
      if (terrain[tile] !== 4) continue;
      for (let i = -2; i <= 2; i++) {
        const [fx, fy] = [cx + 7.5 * i, cy + 3.75 * i];
        floor.poly([fx - 19.5, fy + 8.5, fx + 18, fy - 10.25, fx + 21, fy - 8.75, fx - 16.5, fy + 10]).fill({ color: 0x7a5831, alpha: 0.85 });
        floor.moveTo(fx - 19.5, fy + 8.5).lineTo(fx + 18, fy - 10.25).stroke({ width: 0.6, color: 0xe0bf82, alpha: 0.7 }); // ridge in the sun
      }
    }
  }
  // Floors lie on the finished meadow: first every edge, then every surface, so neighbours of one kind run together
  layer.addChild(...rims, ...floors);
  return layer;
}

const rowPart = (x: number, y: number) => {
  const c = iso(x + (PART - 1) / 2, y - (PART - 1) / 2);
  return { x: c.x, y: c.y, reach: [(TILE_W * PART) / 2 + 12, 80] as [number, number] };
};

/** Blades of grass and small stones, for close-ups only. They mean nothing: no tile holds more or less because of them. */
export function drawTufts(terrain: number[], size: number, pieces: Piece[]): Container {
  const layer = new Container();
  for (let d = 0; d < 2 * size - 1; d++) {
    let row = new Graphics();
    const first = Math.max(0, d - size + 1);
    for (let x = first; x <= Math.min(d, size - 1); x++) {
      if ((x - first) % PART === 0) {
        row = new Graphics();
        layer.addChild(row);
        pieces.push({ art: row, ...rowPart(x, d - x) });
      }
      const tile = (d - x) * size + x;
      if (terrain[tile] !== 1 && terrain[tile] !== 2) continue;
      const c = iso(x, d - x);
      for (let i = 0; i < 5; i++) {
        const [u, v] = [pick(tile, 50 + i) - 0.5, pick(tile, 60 + i) - 0.5];
        const [px, py] = [c.x + (u - v) * 40, c.y + (u + v) * 20];
        const h = 2.2 + 1.6 * pick(tile, 70 + i);
        row.moveTo(px - 1.6, py - h * 0.8).lineTo(px, py).lineTo(px + 0.3, py - h).moveTo(px, py).lineTo(px + 1.9, py - h * 0.7).stroke({ width: 0.7, color: 0x4d7d3c, alpha: 0.55 });
      }
    }
  }
  return layer;
}

const context = (draw: (g: GraphicsContext) => void) => {
  const g = new GraphicsContext();
  draw(g);
  return g;
};

function pine(g: GraphicsContext, x: number, y: number, h: number, tone: number) {
  // Shadow of the crown, away from the sun, in steps that fade outwards, and darker ground around the trunk
  for (const k of [1, 0.86, 0.72]) g.ellipse(x + h * 0.17, y + h * 0.04, h * 0.4 * k, h * 0.14 * k).fill({ color: 0x12281a, alpha: 0.1 });
  for (const k of [1, 0.6]) g.ellipse(x + 2, y + 1, h * 0.13 * k, h * 0.05 * k).fill({ color: 0x0b1a10, alpha: 0.16 });
  g.rect(x - 8, y - h * 0.2, 8, h * 0.22).fill(0x7c5738).rect(x, y - h * 0.2, 8, h * 0.22).fill(0x523722);
  for (let i = 0; i < 4; i++) {
    const base = y - h * (0.12 + 0.2 * i);
    const top = base - h * 0.36;
    const w = h * (0.32 - 0.055 * i);
    g.poly([x - w, base, x, base + w * 0.28, x, top]).fill(shade(tone, 1.18 + 0.07 * i));
    g.poly([x, base + w * 0.28, x + w, base, x, top]).fill(shade(tone, 0.72 + 0.06 * i));
    g.moveTo(x - w, base).lineTo(x, top).stroke({ width: 3, color: 0xe6f7c2, alpha: 0.32 });
  }
}

function stump(g: GraphicsContext, x: number, y: number) {
  g.ellipse(x + 8, y + 3, 26, 11).fill({ color: 0x101c10, alpha: 0.3 });
  g.rect(x - 12, y - 14, 12, 14).fill(0x7a5536).rect(x, y - 14, 12, 14).fill(0x543822).ellipse(x, y - 14, 12, 6).fill(0xd6ae78).ellipse(x, y - 14, 6, 3).stroke({ width: 1.5, color: 0x8f673c, alpha: 0.7 });
}

function rock(g: GraphicsContext, x: number, y: number, s: number) {
  g.ellipse(x + s * 0.28, y + 2, s * 1.16, s * 0.42).fill({ color: 0x131b22, alpha: 0.32 });
  g.poly([x - s, y, x - s * 0.7, y - s * 0.7, x - s * 0.05, y - s, x, y + s * 0.2]).fill(0xcfd3ce);
  g.poly([x, y + s * 0.2, x - s * 0.05, y - s, x + s * 0.65, y - s * 0.6, x + s, y]).fill(0x7b868e);
  g.poly([x - s * 0.7, y - s * 0.7, x - s * 0.05, y - s, x + s * 0.65, y - s * 0.6, x, y - s * 0.5]).fill(0xe6e8e1);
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

/** One tuft per started sixth of the tile's capacity; the furrows belong to the ground, and bare they mean no food. */
const cropArt = Array.from({ length: 7 }, (_, tufts) =>
  context((g) => {
    for (let i = 0; i < tufts; i++) {
      const x = (i % 3) * 52 - 52 + (i > 2 ? 26 : -20);
      const y = i > 2 ? 26 : -20;
      g.ellipse(x + 4, y + 2, 20, 8).fill({ color: 0x2a2410, alpha: 0.25 });
      for (const [dx, h, c] of [[-13, 40, 0xc99a2e], [13, 42, 0xd9ab3c], [0, 54, 0xf0c95a]]) g.poly([x + dx - 6, y, x + dx + 6, y, x + dx + dx * 0.4, y - h]).fill(c);
    }
  }),
);

const basin = (g: GraphicsContext, floor: number) => {
  g.ellipse(8, 6, 124, 65).fill({ color: 0x122214, alpha: 0.16 });
  g.ellipse(0, 0, 118, 62).fill(0x628a4c).ellipse(0, 3, 104, 53).fill(floor);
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
export const WATER = [0, 0.42, 0.62, 0.76, 0.88, 1]; // width of the surface at each level
export function springLevel(stock: number, cap: number): number {
  return stock <= 0 ? 0 : stock === 1 ? 1 : 1 + Math.ceil((4 * stock) / cap);
}
const springArt = Array.from({ length: 6 }, (_, level) =>
  context((g) => {
    basin(g, level ? 0x5c573f : 0x8a7550);
    if (level === 0) for (const [a, b, c, d] of [[-60, -8, -20, 8], [-20, 8, 24, -6], [24, -6, 66, 10], [-20, 8, -28, 30], [24, -6, 18, -30]]) g.moveTo(a, b).lineTo(c, d).stroke({ width: 4, color: 0x57462b });
    else {
      const r = WATER[level];
      g.ellipse(0, 4, 102 * r, 51 * r).fill(0x12708f)
        .ellipse(0, 6, 90 * r, 44 * r).fill(0x1c9dbb)
        .ellipse(-3 * r, 8 * r, 72 * r, 34 * r).fill(0x33bcd0)
        .ellipse(-8 * r, 10 * r, 48 * r, 21 * r).fill(0x66d8de)
        .ellipse(0, 4, 96 * r, 47 * r).stroke({ width: 2.5, color: 0xdaf7ff, alpha: 0.45 })
        .ellipse(-28 * r, -11 * r, 28 * r, 7 * r).fill({ color: 0xebfbff, alpha: 0.78 });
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
  // Cast shadow of walls and roof on the ground, away from the sun
  g.poly([-6, 26, 88, -22, 168, 4, 172, 14, 84, 58, 72, 58]).fill({ color: 0x101c12, alpha: 0.2 }).poly([-6, 26, 88, -22, 140, -5, 142, 3, 62, 43, 50, 43]).fill({ color: 0x101c12, alpha: 0.16 });
  g.poly([-90, -20, 0, 27, 90, -20, 84, -28, 0, 14, -84, -28]).fill({ color: 0x101c12, alpha: 0.3 });
  g.poly([-84, -20, 0, 22, 0, -62, -84, -104]).fill(0xeddac0).poly([0, 22, 84, -20, 84, -104, 0, -62]).fill(0xb6956c);
  g.poly([-84, -104, 0, -62, 0, -62, -42, -160]).fill(0xf2e2cb);
  g.poly([-98, -100, -44, -174, 42, -130, 0, -50]).fill(0x5b7a94).poly([0, -50, 42, -130, 98, -102, 96, -92]).fill(0x3c546b);
  g.moveTo(-44, -174).lineTo(42, -130).stroke({ width: 4, color: 0xa4c0d6, alpha: 0.5 });
  g.poly([12, -138, 28, -130, 28, -164, 12, -172]).fill(0x8a6d56).poly([28, -130, 40, -136, 40, -170, 28, -164]).fill(0x634c3a);
  g.poly([26, 9, 54, -5, 54, -62, 26, -48]).fill(0x4e321f).poly([-58, -42, -30, -28, -30, -56, -58, -70]).fill(0x35536b).poly([-54, -44, -34, -34, -34, -54, -54, -64]).fill(0xffd27a);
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
/** Everybody outside the cast wears stone grey, smoke beige or grey blue, so that the one or two residents of the story are found at once. */
const CLOTH = [0x7f8890, 0x8d8a84, 0x89908a, 0x9a9186, 0x8f8787, 0x7f8c90, 0x8c8b80, 0x868a98];
const SKIN = [0xf2cfae, 0xe0ac84, 0xc68a5e, 0x9a6240, 0x6f4529];
const HAIR = [0x2b2320, 0x4a3022, 0x7a4d2a, 0xb98a4a, 0x8b8a88, 0x30303a];

export const clothOf = (id: string) => cast[id] ?? CLOTH[Math.floor(pick(Number(id.slice(4)), 11) * CLOTH.length)];
export const isCast = (id: string) => id in cast;

export class Figure extends Container {
  readonly npcId: string;
  private readonly body = new Container();
  private readonly legs: Graphics[] = [];
  private readonly arms: Graphics[] = [];
  private readonly shadow = new Graphics()
    .ellipse(13, 5, 47, 17).fill({ color: 0x09130d, alpha: 0.13 })
    .ellipse(10, 4, 38, 14).fill({ color: 0x09130d, alpha: 0.14 }) // cast, away from the sun
    .ellipse(1, 0, 24, 9).fill({ color: 0x08110c, alpha: 0.36 }); // contact
  lying = false;

  constructor(id: string) {
    super();
    this.npcId = id;
    const n = Number(id.slice(4));
    const cloth = clothOf(id);
    const featured = isCast(id);
    const skin = SKIN[Math.floor(pick(n, 12) * SKIN.length)];
    const hair = blend(HAIR[Math.floor(pick(n, 13) * HAIR.length)], 0x5e5a56, featured ? 0 : 0.55);
    const style = Math.floor(pick(n, 14) * 3);
    const outline = { width: featured ? 4 : 3, color: featured ? 0x0e1820 : 0x2a3238, alpha: featured ? 0.85 : 0.6 };

    for (const x of [-10, 10]) {
      const leg = new Graphics().roundRect(-7, 0, 14, 40, 6).fill(shade(cloth, 0.42)).stroke(outline);
      leg.position.set(x, -40);
      this.legs.push(leg);
    }
    const leftArm = new Graphics().roundRect(-6, 0, 12, 42, 6).fill(shade(cloth, 0.96)).stroke(outline);
    leftArm.position.set(-26, -92);
    const rightArm = new Graphics().roundRect(-6, 0, 12, 42, 6).fill(shade(cloth, 0.62)).stroke(outline);
    rightArm.position.set(26, -92);
    this.arms.push(leftArm, rightArm);

    const torso = new Graphics()
      .poly([-20, -98, 0, -103, 0, -30, -27, -34]).fill(shade(cloth, 1.12))
      .poly([0, -103, 20, -98, 27, -34, 0, -30]).fill(shade(cloth, 0.76))
      .poly([-20, -98, 0, -103, 20, -98, 27, -34, 0, -30, -27, -34]).stroke(outline)
      // Sunlit left shoulder highlight
      .poly([-18, -96, -2, -100, -4, -56, -22, -56]).fill({ color: 0xffffff, alpha: featured ? 0.22 : 0.12 })
      .rect(-26, -52, 52, 8).fill(shade(cloth, 0.44))
      .rect(-8, -107, 16, 12).fill(shade(skin, 0.85))
      .circle(0, -120, 21).fill(skin).stroke(outline)
      .ellipse(-7, -126, 8, 6).fill({ color: 0xffffff, alpha: 0.16 })
      .ellipse(9, -118, 11, 17).fill({ color: 0x000000, alpha: 0.12 }); // no face, because the simulation has no emotions
    if (featured) {
      torso.poly([-16, -99, 0, -93, 16, -99, 12, -104, 0, -99, -12, -104]).fill({ color: 0xffffff, alpha: 0.55 });
    }
    if (style === 0) torso.poly([-22, -122, -18, -140, 0, -148, 18, -140, 22, -122, 0, -132]).fill(hair).stroke(outline);
    else if (style === 1) torso.poly([-23, -110, -21, -138, 0, -147, 21, -138, 23, -110, 15, -128, -15, -128]).fill(hair).stroke(outline);
    else torso.ellipse(0, -134, 32, 9).fill(shade(hair, featured ? 1.45 : 1.1)).stroke(outline).poly([-17, -135, -11, -158, 11, -158, 17, -135]).fill(shade(hair, featured ? 1.65 : 1.2)).stroke(outline);
    this.body.addChild(rightArm, ...this.legs, torso, leftArm);
    this.addChild(this.shadow, this.body);
  }

  /** `down` runs from 0 (upright) to 1 (lying). `stride` moves the legs and arms; it has no meaning beyond walking. */
  pose(down: number, walking: boolean, stride: number, scale: number) {
    this.lying = down >= 0.5;
    const swing = walking ? Math.sin(stride) * 0.52 : 0;
    this.legs[0].rotation = swing;
    this.legs[1].rotation = -swing;
    this.arms[0].rotation = -swing * 0.65;
    this.arms[1].rotation = swing * 0.65;
    const lean = walking && down < 0.2 ? 0.05 * Math.cos(stride) : 0;
    this.body.rotation = -1.42 * down + lean;
    this.body.position.set(66 * down, (walking ? -Math.abs(Math.sin(stride)) * 6.5 : 0) + 6 * down);
    this.shadow.scale.set(1 + 1.0 * down, 1);
    this.scale.set(S * scale);
  }
}

export const drop = (size: number, color = 0x8fe3ff) =>
  new Graphics().poly([0, -size * 1.35, size * 0.72, -size * 0.2, 0, size * 0.2, -size * 0.72, -size * 0.2]).fill(color).circle(0, 0, size * 0.78).fill(color).circle(-size * 0.25, -size * 0.1, size * 0.2).fill(0xffffff);
