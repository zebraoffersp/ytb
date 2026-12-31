import { expect, test, type Page } from "@playwright/test";

/** SYNTHETIC data for the viewer controls: an 8x8 island, two residents, 48 hours. Not a simulation result. */
function synthetic() {
  const size = 8;
  const terrain = Array.from({ length: 64 }, (_, i) => (i % 8 === 0 || i % 8 === 7 || i < 8 || i > 55 ? 0 : i === 27 ? 5 : 1));
  let seq = 0;
  const ticks = Array.from({ length: 48 }, (_, i) => {
    const needs = { seq: ++seq, values: [[90, 10, 20, 50], [i < 10 ? 5 : 0, 40, 100, 50]] };
    const x = 2 + (i % 2);
    const actions = [
      { seq: ++seq, npc: 0, type: "MOVE", ok: true, resource: "water", tile: 27, target: null, position: [x, 4], needs: [90, 10, 20, 47], moved: [] },
      i === 5
        ? { seq: ++seq, npc: 1, type: "GATHER", ok: true, resource: "water", tile: 27, target: null, position: [3, 3], needs: [5, 40, 100, 45], moved: [["tile", 27, "water", -1], ["npc", 1, "water", 1]] }
        : { seq: ++seq, npc: 1, type: "REST", ok: true, resource: null, tile: null, target: null, position: [3, 3], needs: [i < 10 ? 5 : 0, 40, 100, 60], moved: [] },
    ];
    return { tick: i + 1, last_seq: ++seq, regen: [], needs, actions, shelters: [] };
  });
  const npcs = [{ id: "npc-000", start: [3, 4], needs: [90, 10, 20, 50], inventory: [0, 0, 0, 0] }, { id: "npc-001", start: [3, 3], needs: [5, 40, 100, 50], inventory: [0, 0, 0, 0] }];
  const bundle = { run_id: "synthetic", scenario: "synthetic", last_tick: 48, last_seq: seq, size, ticks_per_day: 24, phases: [0.02, 0.7, 0.95], terrain, stock: terrain.map((t) => (t === 5 ? 3 : 0)), cap: terrain.map((t) => (t === 5 ? 20 : 0)), npcs, ticks };
  const scene = { scene: 1, start: 0, end: 4, time: [[0, 0], [4, 12]], camera: [[0, { npc: "npc-001" }, 2], [4, { npc: "npc-001" }, 3]], names: [], springs: [], goal: false, gift: null, chart: null, abilities: null, water_left: null, chip: null, light_hour: null, fade_out: 0 };
  const cut = { hero: "npc-001", fps: 30, width: 1920, height: 1080, seconds: 4, frames: 120, scenes: [scene], subtitles: [{ from: 0, to: 4, lines: ["Synthetic"] }], thumbnail: { time: 1, camera: [{ tile: [3, 3] }, 3], text: "A B", tile: 27 } };
  return { bundle, cut };
}

const probe = (page: Page) => page.evaluate(() => (window as any).viewer.probe());

async function open(page: Page, added: object = {}, whole: object = {}) {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const { bundle, cut } = synthetic();
  Object.assign(cut.scenes[0], added);
  Object.assign(cut, whole);
  await page.route("**/replay-data/replay.json", (r) => r.fulfill({ json: bundle }));
  await page.route("**/replay-data/cut.json", (r) => r.fulfill({ json: cut }));
  await page.goto("/replay.html");
  await page.waitForFunction(() => (window as any).viewer);
  return errors;
}

const seek = (page: Page, tick: number) => page.locator("#seek").evaluate((e: HTMLInputElement, t) => ((e.value = String(t)), e.dispatchEvent(new Event("input"))), tick);

test("seek shows the stored state of a tick", async ({ page }) => {
  const errors = await open(page);
  await seek(page, 5);
  await expect.poll(async () => (await probe(page)).time).toBe(5);
  let now = await probe(page);
  expect(now.hud.bars).toEqual([5, 40, 100]);
  expect(now.hud.carried).toBe("Carries: water 0, food 0");
  expect(now.hero).toEqual([3, 3, 0]);
  await seek(page, 30);
  await expect.poll(async () => (await probe(page)).time).toBe(30);
  now = await probe(page);
  expect(now.hud.bars[0]).toBe(0);
  expect(now.hero[2]).toBe(1);
  expect(now.hud.day).toBe("Day 2");
  expect(now.hud.hour).toBe("Hour 5");
  expect(now.hud.carried).toBe("Carries: water 1, food 0");
  expect(errors).toEqual([]);
});

test("play, pause and speed", async ({ page }) => {
  await open(page);
  await page.locator("#speed").selectOption("24");
  await page.getByRole("button", { name: "Play" }).click();
  await expect.poll(async () => (await probe(page)).time).toBeGreaterThan(6);
  await page.getByRole("button", { name: "Pause" }).click();
  const stopped = (await probe(page)).time;
  await page.waitForTimeout(300);
  expect((await probe(page)).time).toBe(stopped);
});

test("track, zoom, pan and mark a spring", async ({ page }) => {
  await open(page);
  await page.locator("#track").selectOption("npc-000");
  await expect.poll(async () => (await probe(page)).hud.name).toBe("Resident 000");
  await page.locator("#track").selectOption("npc-001");
  const canvas = page.locator("canvas");
  const box = (await canvas.boundingBox())!;
  const [cx, cy] = [box.x + box.width / 2, box.y + box.height / 2];
  await page.mouse.move(cx, cy);
  const wide = (await probe(page)).zoom;
  await page.mouse.wheel(0, -900);
  await expect.poll(async () => (await probe(page)).zoom).toBeGreaterThan(wide * 1.5);
  const before = (await probe(page)).hero_on_screen;
  await page.mouse.down();
  await page.mouse.move(cx + 120, cy + 40, { steps: 4 });
  await page.mouse.up();
  const after = (await probe(page)).hero_on_screen;
  expect(after[0] - before[0]).toBeCloseTo((120 * 1920) / box.width, 0);
  // Resident 001 stands on the spring; click the free right side of the basin
  const { zoom } = await probe(page);
  const scale = box.width / 1920;
  await page.mouse.click(box.x + (after[0] + 24 * zoom) * scale, box.y + after[1] * scale);
  await expect.poll(async () => (await probe(page)).hud.labels).toEqual({ 27: "(3,3): 3" });
});

test("the episode plays inside the viewer", async ({ page }) => {
  await open(page);
  await page.getByRole("button", { name: "Watch episode" }).click();
  await expect.poll(async () => (await probe(page)).hud.subtitle).toEqual(["Synthetic"]);
});

test("added layers show stored values", async ({ page }) => {
  const errors = await open(page, {
    time: [[0, 11.5], [4, 12]], heatmap: { from: 0, to: 9 }, trail: 2, focus: { from: 0, to: 9 }, collapses: { from: 0, to: 9, stocked_from: 0 },
    panel: { kind: "collapses", from: 0, to: 9, second_from: 0 }, springs: [{ tile: [3, 3], label: "Spring", from: 0, to: 9, gauge: true }],
  });
  await page.getByRole("button", { name: "Watch episode" }).click();
  await expect.poll(async () => (await probe(page)).fallen).toEqual([[27, 1]]);
  const now = await probe(page);
  expect(now.heat).toBe("1"); // 2 of 20 units
  expect(now.trail).toEqual([27]);
  expect(now.focus[0]).toBeCloseTo(now.hero_on_screen[0], 3);
  expect(now.hud.gauges).toEqual({ 27: 16 });
  expect(now.hud.panel).toEqual(["1", "collapses so far", "1", "different residents", "1", "on a tile that held food or water"]);
  expect(errors).toEqual([]);
});

test("the large HUD shows the same values", async ({ page }) => {
  const layers = { time: [[0, 11.5], [4, 12]], springs: [{ tile: [3, 3], label: "Spring", from: 0, to: 9, gauge: true }], collapses: { from: 0, to: 9, stocked_from: 0 }, panel: { kind: "collapses", from: 0, to: 9, second_from: 0 } };
  const errors = await open(page, layers, { hud: "large" });
  await page.getByRole("button", { name: "Watch episode" }).click();
  await expect.poll(async () => (await probe(page)).hud.gauges).toEqual({ 27: 22 }); // 2 of 20 units, 220 pixels wide
  const { hud } = await probe(page);
  expect(hud.bars).toEqual([0, 40, 100]);
  expect(hud.resident_values).toBe(false); // the panel of the collapse map takes that corner
  expect(hud.subtitle).toEqual(["Synthetic"]);
  expect(errors).toEqual([]);
});

const contextual = { hud: "contextual", outro: { from: 3.5, to: 4, texts: ["NAME", "Line"] } };

test("the contextual HUD shows only what the scene asks for", async ({ page }) => {
  const span = { from: 0, to: 9 };
  const errors = await open(page, { time: [[0, 11.5], [4, 12]], names: ["npc-000", "npc-001"], show: ["status"], status: ["thirst"], panel: { kind: "totals", ...span, rows: [0, 9] } }, contextual);
  await page.getByRole("button", { name: "Watch episode" }).click();
  await expect.poll(async () => (await probe(page)).hud.panel).toEqual(["1", "residents collapsed"]); // the second number is not spoken yet
  const { hud } = await probe(page);
  expect(hud.parts).toEqual(["status"]);
  expect(hud.needs).toEqual(["thirst"]);
  const [a, b] = [hud.boxes["tag npc-000"], hud.boxes["tag npc-001"]];
  expect(Math.max(a[0], b[0]) >= Math.min(a[2], b[2]) || Math.max(a[1], b[1]) >= Math.min(a[3], b[3])).toBe(true); // neighbours, names apart
  await expect.poll(async () => (await probe(page)).hud.outro).toEqual(["NAME", "Line"]);
  const end = (await probe(page)).hud;
  expect(end.parts).toEqual([]);
  expect(Object.keys(end.boxes)).toContain("notice");
  expect(errors).toEqual([]);
});

test("health of the followed resident in large type replaces the name", async ({ page }) => {
  await open(page, { time: [[0, 11.5], [4, 12]], names: ["npc-001"], show: [], vitals: { from: 0, to: 9 }, springs: [{ tile: [3, 3], label: "Spring water", from: 0, to: 9, big: true }] }, { hud: "contextual" });
  await page.getByRole("button", { name: "Watch episode" }).click();
  await expect.poll(async () => (await probe(page)).hud.vital).toBe("001 health: 0");
  const { hud } = await probe(page);
  expect(hud.labels).toEqual({ 27: "Spring water: 2" });
  expect(Object.keys(hud.boxes)).not.toContain("tag npc-001");
});

test("a scene shows its own world, and nothing of the one before stays", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const { bundle, cut } = synthetic();
  const other = synthetic().bundle; // the same start, but resident 001 walks away, keeps its health, and the spring stays full
  other.run_id = "synthetic-b";
  for (const tick of other.ticks) {
    tick.needs.values[1] = [80, 5, 5, 50];
    Object.assign(tick.actions[1], { type: "MOVE", position: [5, 5], needs: [80, 5, 5, 50], moved: [] });
  }
  const span = { from: 0, to: 99 };
  const base = { ...cut.scenes[0], show: ["status"], status: ["health"], names: ["npc-001"], hero: "npc-001", springs: [{ tile: [3, 3], label: "Water", ...span }], dip_in: 0, dip_out: 0, banner_to: null };
  const scene = (scene: number, world: string, extra: object) => ({ ...base, scene, world, start: 2 * scene - 2, end: 2 * scene, time: [[2 * scene - 2, 20], [2 * scene, 20.5]], camera: [[2 * scene - 2, { npc: "npc-001" }, 2], [2 * scene, { npc: "npc-001" }, 2]], ...extra });
  const layers = { collapses: { ...span, stocked_from: 0 }, trail: 2, heatmap: undefined };
  const spec = (run_id: string, label: string, policy_label: string, replay: string) => ({ run_id, label, policy_label, replay });
  Object.assign(cut, { hud: "contextual", seconds: 6, frames: 180, subtitles: [], scenes: [scene(1, "a", layers), scene(2, "b", { dip_in: 0.3, dip_out: 0.3, banner_to: 3.6 }), scene(3, "a", layers)], worlds: { a: spec("synthetic", "World A", "one rule", "replay_a.json"), b: spec("synthetic-b", "World B", "other rule", "replay_b.json") } });
  Object.assign(cut.thumbnail, { world: "b" });
  await page.route("**/replay-data/replay_a.json", (r) => r.fulfill({ json: bundle }));
  await page.route("**/replay-data/replay_b.json", (r) => r.fulfill({ json: other }));
  await page.route("**/replay-data/cut.json", (r) => r.fulfill({ json: cut }));
  await page.goto("/replay.html?render");
  await page.waitForFunction(() => (window as any).cinema);
  const frame = (i: number) => page.evaluate((n) => (window as any).cinema.frame(n), i);
  const first = await frame(30);
  const b = (await frame(60)).probe;
  const again = await frame(30);
  const back = (await frame(120)).probe;
  expect(first.probe).toMatchObject({ world: "a", run_id: "synthetic", hero: [3, 3, 1], trail: [27] });
  expect(first.probe.fallen).toEqual([[27, 1]]);
  expect(first.probe.hud).toMatchObject({ world: "World A · one rule", bars: [0, 40, 100], labels: { 27: "Water: 2" } });
  expect(b).toMatchObject({ world: "b", run_id: "synthetic-b", hero: [5, 5, 0] });
  expect(b.hud).toMatchObject({ world: "World B · other rule", bars: [80, 5, 5], labels: { 27: "Water: 3" } });
  expect(b).not.toHaveProperty("fallen");
  expect(b).not.toHaveProperty("trail");
  expect(b.people).toHaveLength(2); // the first frame of a scene reports everyone
  expect(Object.keys(b.hud.boxes)).toEqual(expect.arrayContaining(["notice", "world"]));
  expect(again).toEqual(first); // the same picture and the same values, whatever was drawn in between
  expect(back).toMatchObject({ world: "a", hero: [3, 3, 1], hud: { bars: [0, 40, 100], labels: { 27: "Water: 2" } } });
  expect((await page.evaluate(() => (window as any).cinema.state(20, "b"))).run_id).toBe("synthetic-b");
  expect((await page.evaluate(() => (window as any).cinema.thumbnail())).probe.run_id).toBe("synthetic-b");
  expect(errors).toEqual([]);
});

test("signs of actions follow the stored events, and a frame repeats whatever was drawn before it", async ({ playwright, baseURL }) => {
  // Drawn on the processor, as a release is: a graphics card may round single pixels differently each time
  const browser = await playwright.chromium.launch({ channel: "msedge", args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
  const page = await browser.newPage({ baseURL });
  const { bundle, cut } = synthetic();
  // Hour 6: resident 001 takes water at 5.95, the last action of the hour; resident 000 walks in every hour and arrives at 0.7 of it
  Object.assign(cut.scenes[0], { time: [[0, 5], [4, 6]], camera: [[0, { npc: "npc-001" }, 3], [4, { npc: "npc-001" }, 3]] });
  await page.route("**/replay-data/replay.json", (r) => r.fulfill({ json: bundle }));
  await page.route("**/replay-data/cut.json", (r) => r.fulfill({ json: cut }));
  await page.goto("/replay.html?render");
  await page.waitForFunction(() => (window as any).cinema);
  const frame = (i: number) => page.evaluate((n) => (window as any).cinema.frame(n), i);
  const [walk, take] = bundle.ticks[5].actions;
  const early = await frame(45);
  expect(early.probe.signs).toEqual([["walk", walk.seq, 0]]);
  expect((await frame(100)).probe).not.toHaveProperty("signs"); // arrived, and nothing taken yet
  expect((await frame(117)).probe.signs).toEqual([["gather", take.seq, 1]]);
  expect(await frame(45)).toEqual(early);
  await browser.close();
});

test("a chart of the experiment shows no value before it is spoken, and draws every value in its place", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const { bundle, cut } = synthetic();
  const base = { ...cut.scenes[0], show: [], status: [], hero: "npc-001", world: "a", dip_in: 0, dip_out: 0, banner_to: null };
  const scene = (scene: number, chart: object) => ({ ...base, scene, start: 4 * scene - 4, end: 4 * scene, time: [[4 * scene - 4, 1], [4 * scene, 2]], camera: [[4 * scene - 4, { npc: "npc-001" }, 1], [4 * scene, { npc: "npc-001" }, 1]], study: { from: 4 * scene - 4, to: 4 * scene, rows: [4 * scene - 3.5, 4 * scene - 2], chart } });
  const policies = { A: "a", B: "b" };
  const charts = [
    { kind: "seeds", policies, seeds: [1, 2], rows: [[40, 10], [20, 0]], medians: [30, 5], population: 2 },
    { kind: "trips", policies, shares: { started_to_little: { A: 50, B: 0.4 }, changed_before_empty: { A: 5, B: 25 } }, little: 2 },
    { kind: "sides", worlds: ["a", "b"], only_first: 5, only_second: 3, both: 1, population: 12 },
  ];
  const world = (label: string) => ({ run_id: label, label, policy_label: "rule", replay: "replay_a.json" });
  Object.assign(cut, { hud: "contextual", seconds: 12, frames: 360, subtitles: [], scenes: charts.map((c, i) => scene(i + 1, c)), worlds: { a: world("World A"), b: world("World B") }, thumbnail_candidates: [{ time: 1, camera: [{ tile: [3, 3] }, 3], text: "C D", tile: 27, world: "b", hero: "npc-000" }] });
  Object.assign(cut.thumbnail, { world: "a" });
  await page.route("**/replay-data/replay_a.json", (r) => r.fulfill({ json: bundle }));
  await page.route("**/replay-data/cut.json", (r) => r.fulfill({ json: cut }));
  await page.goto("/replay.html?render");
  await page.waitForFunction(() => (window as any).cinema);
  const study = async (second: number) => (await page.evaluate((n) => (window as any).cinema.frame(n), Math.round(second * 30))).probe.hud.study;
  expect((await study(0.2)).marks).toEqual([]);
  const one = await study(1.5);
  expect(one.marks).toEqual([["a", 0, 600], ["a", 1, 300]]); // the axis ends at 40
  expect(one.texts).toContain("30");
  expect(one.texts).not.toContain("5");
  expect((await study(3)).marks.slice(2)).toEqual([["b", 0, 150], ["b", 1, 0]]);
  expect(one.colours).toEqual({ a: "#c98500", b: "#3987e5" });
  const two = await study(7.5);
  expect(two.marks.map((m: any[]) => [m[0], m[1], Math.round(m[2])])).toEqual([["a", 0, 380], ["b", 0, 3], ["a", 1, 38], ["b", 1, 190]]);
  expect(two.texts).toEqual(expect.arrayContaining(["50%", "<1%", "5%", "25%"]));
  expect((await study(11.8)).marks).toEqual([["a", 0, 5], ["b", 1, 3], ["both", 2, 1], ["neither", 3, 3]]);
  expect(await page.evaluate(() => (window as any).cinema.candidates)).toBe(1);
  expect((await page.evaluate(() => (window as any).cinema.thumbnail(0))).probe).toMatchObject({ run_id: "synthetic", world: "b", hero: [2, 4, 0] }); // resident 000 has left [3, 4] in tick 1
  expect(errors).toEqual([]);
});

test("figures of many islands stand on a neutral ground, without world, legend or clock", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const { bundle, cut } = synthetic();
  const base = { ...cut.scenes[0], hero: "npc-001", world: "a", dip_in: 0, dip_out: 0, banner_to: null };
  const scene = (scene: number, rows: number[], chart: object) => ({ ...base, scene, start: 4 * scene - 4, end: 4 * scene, time: [[4 * scene - 4, 1], [4 * scene, 2]], camera: [[4 * scene - 4, { npc: "npc-001" }, 1], [4 * scene, { npc: "npc-001" }, 1]], show: scene === 2 ? ["clock"] : [], study: { from: 4 * scene - 4, to: 4 * scene, rows: rows.map((r) => 4 * scene - 4 + r), chart } });
  const share = { kind: "share", policies: { A: "a", B: "b" }, seeds: [1, 2], measure: "started_to_little", shares: { A: 50, B: 0.4 }, little: 2 };
  const score = { kind: "score", world: "a", npc: "npc-001", tick: 1, tiles: [27, 28], water: [13, 11], steps: [4, 1], others: [0, 1], step_cost: 1, crowd_cost: 2, scores: [9, 8] };
  const world = (label: string) => ({ run_id: label, label, policy_label: "rule", replay: "replay_a.json" });
  Object.assign(cut, { hud: "contextual", seconds: 8, frames: 240, subtitles: [], scenes: [scene(1, [0.5, 2], share), scene(2, [0.3, 0.6, 1, 2.5], score)], worlds: { a: world("World A"), b: world("World B") } });
  Object.assign(cut.thumbnail, { world: "a" });
  await page.route("**/replay-data/replay_a.json", (r) => r.fulfill({ json: bundle }));
  await page.route("**/replay-data/cut.json", (r) => r.fulfill({ json: cut }));
  await page.goto("/replay.html?render");
  await page.waitForFunction(() => (window as any).cinema);
  const hud = async (second: number) => (await page.evaluate((n) => (window as any).cinema.frame(n), Math.round(second * 30))).probe.hud;
  const chart = await hud(3.5);
  expect(chart.study.box).toEqual([0, 0, 1920, 1080]);
  expect(chart.study.texts).toEqual(expect.arrayContaining(["Across 2 other islands", "50%", "<1%"]));
  expect(chart.world ?? null).toBeNull();
  expect(Object.keys(chart.boxes)).toContain("notice");
  expect(Object.keys(chart.boxes)).not.toEqual(expect.arrayContaining(["world"]));
  // The choice against a crowd: no result before all its terms, and every term is written down
  const early = await hud(5.6);
  expect(early.world).toBe("World A · rule");
  expect(early.study.texts).toEqual(expect.arrayContaining(["13", "11", "\u22124", "\u22121", "\u22122"]));
  expect(early.study.texts).not.toContain("9");
  expect((await hud(7.8)).study.texts).toEqual(expect.arrayContaining(["9", "8"]));
  expect(errors).toEqual([]);
});

test("missing replay data is reported", async ({ page }) => {
  await page.route("**/replay-data/**", (r) => r.fulfill({ status: 404 }));
  await page.goto("/replay.html");
  await expect(page.getByRole("alert")).toContainText("is missing (HTTP 404)");
});
