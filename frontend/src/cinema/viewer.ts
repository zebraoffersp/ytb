/** Controls for free viewing: seek by tick, pause, play, speed, camera tracking, zoom, pan, and marking a resident or tile. */
import { fromIso, iso } from "./art";
import { viewAt, type View } from "./view";
import type { Cut } from "./cut";
import type { Stage } from "./stage";

const element = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;

export function startViewer(stage: Stage, cut: Cut) {
  const { replay } = stage;
  const last = replay.bundle.last_tick;
  const [seek, speed, track, play, episode, info] = [element<HTMLInputElement>("seek"), element<HTMLSelectElement>("speed"), element<HTMLSelectElement>("track"), element<HTMLButtonElement>("play"), element<HTMLButtonElement>("episode"), element("info")];
  const state = { time: 0, seconds: 0, playing: false, episode: false, hero: Number(cut.hero.slice(4)), follow: true, camera: { ...iso(31.5, 31.5), zoom: 0.5 }, tile: null as number | null };
  seek.max = String(last);
  for (const npc of replay.bundle.npcs) track.add(new Option(`Resident ${npc.id.slice(4)}`, npc.id));
  track.value = cut.hero;
  document.body.classList.add("viewer");

  const view = (): View => {
    if (state.episode) return viewAt(replay, cut, state.seconds);
    if (state.follow) {
      const p = replay.place(state.hero, state.time);
      Object.assign(state.camera, iso(p.x, p.y));
    }
    return {
      time: state.time, seconds: state.seconds, camera: state.camera, hero: state.hero, names: [], goal: true, gift: null, chart: null, abilities: 0, waterLeft: null, chip: null,
      springs: state.tile === null ? [] : [{ tile: state.tile, label: `(${state.tile % replay.bundle.size},${Math.floor(state.tile / replay.bundle.size)})`, alpha: 1 }],
      subtitle: null, lightHour: null, speed: state.playing ? Number(speed.value) : 0, fade: 0, headline: null,
    };
  };
  let before = performance.now();
  const loop = (now: number) => {
    const passed = Math.min(0.1, (now - before) / 1000);
    before = now;
    if (state.playing || !state.episode) state.seconds += passed;
    if (state.episode && state.seconds >= cut.seconds) Object.assign(state, { seconds: cut.seconds - 0.001, playing: false });
    if (state.playing && !state.episode) state.time = Math.min(last, state.time + passed * Number(speed.value));
    const v = view();
    stage.draw(v);
    if (document.activeElement !== seek) seek.value = String(Math.floor(v.time));
    play.textContent = state.playing ? "Pause" : "Play";
    episode.textContent = state.episode ? "Leave episode" : "Watch episode";
    info.textContent = `Tick ${v.time.toFixed(2)} of ${last}, event ${replay.cursor(v.time)}`;
    requestAnimationFrame(loop);
  };
  play.onclick = () => (state.playing = !state.playing);
  episode.onclick = () => Object.assign(state, { episode: !state.episode, seconds: 0, playing: !state.episode });
  seek.oninput = () => Object.assign(state, { time: Number(seek.value), episode: false });
  track.onchange = () => Object.assign(state, { hero: Number(track.value.slice(4)), follow: true, episode: false });
  const canvas = stage.app.canvas;
  const ratio = () => stage.width / canvas.clientWidth;
  canvas.onwheel = (event) => {
    event.preventDefault();
    state.camera.zoom = Math.min(8, Math.max(0.35, state.camera.zoom * Math.exp(-event.deltaY / 600)));
  };
  let drag: { x: number; y: number; moved: boolean } | null = null;
  canvas.onpointerdown = (event) => {
    drag = { x: event.clientX, y: event.clientY, moved: false };
    canvas.setPointerCapture(event.pointerId);
  };
  canvas.onpointermove = (event) => {
    if (!drag) return;
    const [dx, dy] = [event.clientX - drag.x, event.clientY - drag.y];
    if (!drag.moved && Math.hypot(dx, dy) < 4) return;
    state.follow = false;
    state.camera.x -= (dx * ratio()) / state.camera.zoom;
    state.camera.y -= (dy * ratio()) / state.camera.zoom;
    drag = { x: event.clientX, y: event.clientY, moved: true };
  };
  canvas.onpointerup = (event) => {
    if (drag && !drag.moved && !state.episode) {
      const box = canvas.getBoundingClientRect();
      const zoom = state.camera.zoom;
      const px = state.camera.x + ((event.clientX - box.left) * ratio() - stage.width / 2) / zoom;
      const py = state.camera.y + ((event.clientY - box.top) * ratio() - stage.height / 2 + Math.min(70, zoom * 40)) / zoom;
      const near = stage.world.figures.findIndex((_, i) => Math.hypot(stage.world.feet(i).x - px, stage.world.feet(i).y - 14 - py) < 16);
      const t = fromIso(px, py);
      const tile = Math.round(t.y) * replay.bundle.size + Math.round(t.x);
      if (near >= 0) {
        track.value = replay.bundle.npcs[near].id;
        Object.assign(state, { hero: near, follow: true });
      } else state.tile = replay.bundle.cap[tile] ? tile : null;
    }
    drag = null;
  };
  Object.assign(window, { viewer: { probe: () => stage.probe(false) } });
  requestAnimationFrame(loop);
}
