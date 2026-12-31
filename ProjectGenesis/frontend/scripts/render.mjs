/** Renders the replay page frame by frame in the installed Edge, without a clock: frame i always shows second i / fps.
 *
 *  node scripts/render.mjs --out <folder> [--workers 4] [--video] [--states] [--thumbnail] [--stills 1.5,30] [--frames 0-90] [--gpu]
 *
 *  --video      every frame to lossless segments, plus frames.ndjson (what each frame shows, and its hash)
 *  --states     states.ndjson: what is on screen at every whole tick
 *  --stills     single frames as PNG, by second
 *  --gpu        faster, but the graphics card may round a few pixels differently each time;
 *               without it the picture is drawn on the processor and repeats exactly */
import { chromium } from "@playwright/test";
import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { once } from "node:events";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { parseArgs } from "node:util";
import { preview } from "vite";

const { values: options } = parseArgs({
  options: { out: { type: "string" }, workers: { type: "string", default: "4" }, port: { type: "string", default: "5199" }, video: { type: "boolean" }, states: { type: "boolean" }, thumbnail: { type: "boolean" }, stills: { type: "string" }, frames: { type: "string" }, gpu: { type: "boolean" } },
});
if (!options.out) throw new Error("--out is required");
const workers = Number(options.workers);
if (!Number.isInteger(workers) || workers < 1) throw new Error(`--workers must be a whole number from 1, not ${options.workers}`);
const out = resolve(options.out);
mkdirSync(out, { recursive: true });
const started = Date.now();
const save = (name, content) => {
  if (existsSync(join(out, name))) throw new Error(`${name} already exists in ${out}`);
  writeFileSync(join(out, name), content);
};

const server = await preview({ preview: { host: "127.0.0.1", port: Number(options.port), strictPort: true } });
const browser = await chromium.launch({ channel: "msedge", args: options.gpu ? ["--ignore-gpu-blocklist"] : ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
const errors = [];

async function open() {
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));
  await page.goto(`http://127.0.0.1:${options.port}/replay.html?render`);
  await page.waitForFunction(() => window.cinema || document.getElementById("message").textContent, null, { timeout: 60000 });
  const message = await page.locator("#message").textContent();
  if (message) throw new Error(message);
  return page;
}

async function segment(index, first, last) {
  const page = await open();
  const file = join(out, `segment_${String(index).padStart(2, "0")}.mkv`);
  const encoder = spawn("ffmpeg", ["-v", "error", "-n", "-f", "image2pipe", "-c:v", "png", "-framerate", "30", "-i", "-", "-c:v", "libx264rgb", "-qp", "0", "-preset", "ultrafast", "-threads", "3", file], { stdio: ["pipe", "ignore", "inherit"] });
  const closed = once(encoder, "close");
  const lines = [];
  for (let i = first; i < last; i++) {
    const { probe, png } = await page.evaluate((n) => window.cinema.frame(n), i);
    const image = Buffer.from(png, "base64");
    lines.push(JSON.stringify({ frame: i, png_sha256: createHash("sha256").update(image).digest("hex"), png_bytes: image.length, ...probe }));
    if (!encoder.stdin.write(image)) await once(encoder.stdin, "drain");
  }
  encoder.stdin.end();
  const [code] = await closed;
  if (code !== 0) throw new Error(`ffmpeg failed on segment ${index} (exit ${code})`);
  await page.close();
  return lines;
}

const result = {};
try {
  const page = await open();
  const frames = await page.evaluate(() => window.cinema.frames);
  result.graphics = await page.evaluate(() => {
    const gl = document.createElement("canvas").getContext("webgl2");
    const info = gl.getExtension("WEBGL_debug_renderer_info");
    return info ? gl.getParameter(info.UNMASKED_RENDERER_WEBGL) : "unknown";
  });
  for (const second of options.stills?.split(",").map(Number) ?? []) {
    const { png } = await page.evaluate((n) => window.cinema.frame(n), Math.round(second * 30));
    save(`still_${second.toFixed(1).padStart(5, "0")}.png`, Buffer.from(png, "base64"));
  }
  if (options.thumbnail) {
    const { probe, png } = await page.evaluate(() => window.cinema.thumbnail());
    save("thumbnail_1080.png", Buffer.from(png, "base64"));
    save("thumbnail_probe.json", `${JSON.stringify(probe)}\n`);
    for (let n = 2; n < 2 + (await page.evaluate(() => window.cinema.candidates)); n++) {
      const other = await page.evaluate((i) => window.cinema.thumbnail(i), n - 2);
      save(`thumbnail_${n}_1080.png`, Buffer.from(other.png, "base64"));
      save(`thumbnail_${n}_probe.json`, `${JSON.stringify(other.probe)}\n`);
    }
  }
  if (options.states) {
    const lines = [];
    const [ticks, worlds] = await page.evaluate(() => [window.cinema.ticks, window.cinema.worlds]);
    for (const world of worlds ?? [undefined]) for (let tick = 0; tick <= ticks; tick++) lines.push(JSON.stringify(await page.evaluate(([t, w]) => window.cinema.state(t, w), [tick, world])));
    save("states.ndjson", `${lines.join("\n")}\n`);
  }
  await page.close();
  if (options.video) {
    const [first, last] = options.frames?.split("-").map(Number) ?? [0, frames];
    if (!(Number.isInteger(first) && Number.isInteger(last) && 0 <= first && first < last && last <= frames)) throw new Error(`--frames ${options.frames} is not a part of 0-${frames}`);
    const pieces = Math.min(workers, last - first); // no segment may be empty
    const cuts = Array.from({ length: pieces + 1 }, (_, i) => first + Math.round(((last - first) * i) / pieces));
    const parts = await Promise.all(cuts.slice(1).map((end, i) => segment(i, cuts[i], end)));
    save("frames.ndjson", `${parts.flat().join("\n")}\n`);
    save("segments.txt", cuts.slice(1).map((_, i) => `file 'segment_${String(i).padStart(2, "0")}.mkv'\n`).join(""));
    result.frames = frames;
  }
  if (errors.length) throw new Error(`page errors: ${errors.join("; ")}`);
} finally {
  await browser.close();
  await server.close();
}
console.log(JSON.stringify({ ...result, seconds: (Date.now() - started) / 1000 }));
process.exit(0);
