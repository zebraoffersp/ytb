/** Stored history of one run. Nothing here decides anything: values come from the bundle exported by backend/cinema. */

export type Action = {
  seq: number;
  npc: number;
  type: string;
  ok: boolean;
  resource: string | null;
  tile: number | null;
  target: number | null;
  position: [number, number] | null;
  needs: number[] | null;
  moved: [string, number, string, number][];
};

type Tick = {
  tick: number;
  last_seq: number;
  regen: [number, number, number][];
  needs: { seq: number; values: (number[] | null)[] };
  actions: Action[];
  shelters: [number, number, number][];
};

export type Bundle = {
  run_id: string;
  scenario: string;
  last_tick: number;
  last_seq: number;
  size: number;
  ticks_per_day: number;
  phases: [number, number, number];
  terrain: number[];
  stock: number[];
  cap: number[];
  npcs: { id: string; start: [number, number]; needs: number[]; inventory: number[] }[];
  ticks: Tick[];
};

const RESOURCES = ["food", "water", "wood", "stone"];

/** Values with the event number from which they hold. */
class History<T> {
  seqs = [0];
  values: T[];
  constructor(first: T) {
    this.values = [first];
  }
  get last(): T {
    return this.values[this.values.length - 1];
  }
  add(seq: number, value: T) {
    this.seqs.push(seq);
    this.values.push(value);
  }
  at(seq: number): T {
    let low = 0;
    let high = this.seqs.length - 1;
    while (low < high) {
      const middle = (low + high + 1) >> 1;
      if (this.seqs[middle] <= seq) low = middle;
      else high = middle - 1;
    }
    return this.values[low];
  }
}

export type Place = { x: number; y: number; walking: boolean };

export class Replay {
  readonly bundle: Bundle;
  readonly needs: History<number[]>[];
  readonly inventory: History<number[]>[];
  readonly stock: History<number>[];
  readonly shelters: [number, number, number][] = [];
  /** Every time the health of a resident reached zero; `stocked`: food or water lay on the tile right after that event. */
  readonly collapses: { seq: number; npc: number; tile: number; stocked: boolean }[] = [];
  private readonly positions: [number, number][][];
  private readonly byNpc: Action[][] = [];
  private readonly times = new Map<number, number>();

  constructor(bundle: Bundle) {
    this.bundle = bundle;
    this.needs = bundle.npcs.map((n) => new History(n.needs));
    this.inventory = bundle.npcs.map((n) => new History(n.inventory));
    this.stock = bundle.stock.map((s) => new History(s));
    this.positions = [bundle.npcs.map((n) => n.start)];
    for (const tick of bundle.ticks) this.reduce(tick);
  }

  private reduce(tick: Tick) {
    for (const [seq, tile, after] of tick.regen) this.stock[tile].add(seq, after);
    const places = [...this.positions[this.positions.length - 1]];
    tick.needs.values.forEach((value, npc) => {
      if (!value) return;
      if (value[0] === 0 && this.needs[npc].last[0] > 0) {
        const tile = places[npc][1] * this.bundle.size + places[npc][0];
        this.collapses.push({ seq: tick.needs.seq, npc, tile, stocked: [4, 5].includes(this.bundle.terrain[tile]) && this.stock[tile].last > 0 });
      }
      this.needs[npc].add(tick.needs.seq, value);
    });
    const acts: Action[] = [];
    tick.actions.forEach((action, i) => {
      acts[action.npc] = action;
      this.times.set(action.seq, tick.tick - 1 + this.phase(i, tick.actions.length));
      if (action.needs) this.needs[action.npc].add(action.seq, action.needs);
      if (action.position) places[action.npc] = action.position;
      for (const [where, id, resource, delta] of action.moved) {
        if (where === "tile") this.stock[id].add(action.seq, this.stock[id].last + delta);
        else {
          const next = [...this.inventory[id].last];
          next[RESOURCES.indexOf(resource)] += delta;
          this.inventory[id].add(action.seq, next);
        }
      }
    });
    this.positions.push(places);
    this.byNpc.push(acts);
    this.shelters.push(...tick.shelters);
  }

  private phase(index: number, count: number): number {
    const [, first, last] = this.bundle.phases;
    return first + ((last - first) * index) / Math.max(count - 1, 1);
  }

  /** Tick in progress; exactly on an hour it is the tick just finished. */
  tick(time: number): number {
    return Math.min(this.bundle.last_tick, Math.max(1, Math.ceil(time)));
  }

  eventTime(seq: number): number {
    return this.times.get(seq)!;
  }

  /** Number of the last event already shown at this display time. */
  cursor(time: number): number {
    if (time <= 0) return 0;
    const number = this.tick(time);
    const tick = this.bundle.ticks[number - 1];
    if (time >= number) return tick.last_seq;
    if (time < number - 1 + this.bundle.phases[0]) return number > 1 ? this.bundle.ticks[number - 2].last_seq : 0;
    let shown = tick.needs.seq;
    for (const action of tick.actions) {
      if (this.times.get(action.seq)! > time) return shown;
      shown = action.seq;
    }
    return tick.last_seq;
  }

  action(npc: number, time: number): Action | undefined {
    return this.byNpc[this.tick(time) - 1]?.[npc];
  }

  actions(time: number): Action[] {
    return this.bundle.ticks[this.tick(time) - 1].actions;
  }

  /** Share of this hour's action already carried out by an NPC, 0 to 1. */
  progress(npc: number, time: number): number {
    if (time <= 0) return 0;
    const start = this.tick(time) - 1;
    const action = this.action(npc, time)!;
    return Math.min(1, (time - start) / (this.times.get(action.seq)! - start));
  }

  tileAt(npc: number, tick: number): [number, number] {
    return this.positions[Math.max(0, Math.min(tick, this.bundle.last_tick))][npc];
  }

  /** Between hours the figure glides from the old tile to the new one; it arrives when its own event happens. */
  place(npc: number, time: number): Place {
    if (time <= 0) return { x: this.tileAt(npc, 0)[0], y: this.tileAt(npc, 0)[1], walking: false };
    const tick = this.tick(time);
    const [ax, ay] = this.tileAt(npc, tick - 1);
    const [bx, by] = this.tileAt(npc, tick);
    const u = this.progress(npc, time);
    return { x: ax + (bx - ax) * u, y: ay + (by - ay) * u, walking: u < 1 && (ax !== bx || ay !== by) };
  }

  total(resourceTerrain: number, seq: number, tiles?: Set<number>): number {
    let sum = 0;
    this.bundle.terrain.forEach((terrain, tile) => {
      if (terrain === resourceTerrain && (!tiles || tiles.has(tile))) sum += this.stock[tile].at(seq);
    });
    return sum;
  }

  /** Land tiles within a number of walking steps. */
  within(x: number, y: number, steps: number): Set<number> {
    const { size, terrain } = this.bundle;
    const reached = new Set([y * size + x]);
    let layer = [y * size + x];
    for (let i = 0; i < steps; i++) {
      const next: number[] = [];
      for (const tile of layer)
        for (const [dx, dy] of [[0, -1], [1, 0], [0, 1], [-1, 0]]) {
          const nx = (tile % size) + dx;
          const ny = Math.floor(tile / size) + dy;
          const to = ny * size + nx;
          if (nx < 0 || ny < 0 || nx >= size || ny >= size || terrain[to] === 0 || reached.has(to)) continue;
          reached.add(to);
          next.push(to);
        }
      layer = next;
    }
    return reached;
  }

  /** Fewest walking steps between two tiles. */
  steps(x: number, y: number, tile: number): number {
    for (let n = 0; n < 2 * this.bundle.size; n++) if (this.within(x, y, n).has(tile)) return n;
    return NaN;
  }

  day(time: number): number {
    return Math.floor((this.tick(time) - 1) / this.bundle.ticks_per_day) + 1;
  }

  hour(time: number): number {
    return (this.tick(time) - 1) % this.bundle.ticks_per_day;
  }
}
