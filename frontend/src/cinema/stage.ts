import { Application, Container, Graphics, Sprite } from "pixi.js";
import { fromIso, iso } from "./art";
import { Hud, textDetail } from "./hud";
import type { Replay } from "./replay";
import type { View } from "./view";
import { glowTexture, spotlight, World } from "./world";

const SEA = 0x1c6478;
/** Light by hour of the simulated day. The simulation has hours but no light, so this is staging. */
const LIGHT: [number, number][] = [[0, 0x9aa7d4], [4, 0xa3add6], [6, 0xe3c4b4], [8, 0xfff6e6], [16, 0xfff3dc], [18, 0xf2c4a0], [20, 0xb0afd4], [24, 0x9aa7d4]];

function lightAt(hour: number): number {
  const i = LIGHT.findIndex(([h]) => h > hour) || 1;
  const [[a, from], [b, to]] = [LIGHT[i - 1], LIGHT[i]];
  const u = (hour - a) / (b - a);
  const part = (shift: number) => Math.round(((from >> shift) & 255) * (1 - u) + ((to >> shift) & 255) * u) << shift;
  return part(16) | part(8) | part(0);
}

export class Stage {
  readonly app = new Application();
  world!: World;
  hud!: Hud;
  private readonly scene = new Container();
  private readonly light = new Graphics();
  private readonly fade = new Graphics();
  private readonly focus = new Sprite(spotlight());
  private view: View | null = null;

  constructor(readonly replay: Replay, readonly width: number, readonly height: number, private readonly size?: "large" | "contextual") {}

  async start(host: HTMLElement) {
    await Promise.all(["500", "600", "700"].map((w) => document.fonts.load(`${w} 40px Inter`)));
    await this.app.init({ width: this.width, height: this.height, background: SEA, antialias: true, autoStart: false, preference: "webgl", preserveDrawingBuffer: true });
    host.appendChild(this.app.canvas);
    this.world = new World(this.replay);
    textDetail(!!this.size);
    this.hud = new Hud(this.replay, this.width, this.height, this.size);
    this.scene.addChild(this.world);
    this.light.rect(0, 0, this.width, this.height).fill(0xffffff);
    this.light.blendMode = "multiply";
    const vignette = new Sprite(glowTexture("rgba(4,12,20,0)", "rgba(4,12,20,0.62)", 0.62));
    vignette.anchor.set(0.5);
    vignette.position.set(this.width / 2, this.height / 2);
    vignette.setSize(this.width * 1.3, this.height * 1.42);
    this.fade.rect(0, 0, this.width, this.height).fill(0x000000);
    this.focus.anchor.set(0.5);
    this.focus.setSize(4 * this.width);
    this.app.stage.addChild(this.scene, this.light, vignette, this.focus, this.hud, this.fade);
  }

  draw(view: View) {
    this.view = view;
    const seq = this.replay.cursor(view.time);
    const { x, y, zoom } = view.camera;
    // The subject sits a little above the centre, clear of the subtitles.
    const lift = Math.min(70, zoom * 40);
    this.scene.scale.set(zoom);
    this.scene.position.set(this.width / 2 - x * zoom, this.height / 2 - lift - y * zoom);
    this.world.draw(view, seq);
    this.focus.visible = !!view.focus;
    if (view.focus) {
      const feet = this.world.feet(view.hero);
      this.focus.alpha = view.focus;
      this.focus.position.set(this.scene.x + feet.x * zoom, this.scene.y + (feet.y - 14) * zoom);
    }
    this.light.tint = lightAt(view.lightHour ?? view.time % 24);
    const { size } = this.replay.bundle;
    this.hud.draw(view, seq, (px, py) => ({ x: this.scene.x + px * zoom, y: this.scene.y + py * zoom }), (npc) => this.world.feet(npc), (tile) => iso(tile % size, Math.floor(tile / size)));
    this.fade.alpha = view.fade;
    this.app.render();
  }

  /** What is on screen now, read back from the display objects rather than from the replay. */
  probe(full: boolean) {
    const { world, view } = this;
    const people = world.figures.map((f, i) => {
      const t = fromIso(f.x - world.offsets[i][0], f.y - world.offsets[i][1]);
      return [Math.round(t.x * 1000) / 1000, Math.round(t.y * 1000) / 1000, f.lying ? 1 : 0];
    });
    const hero = view!.hero;
    const feet = world.feet(hero);
    return {
      time: view!.time,
      seconds: view!.seconds,
      hero: people[hero],
      hero_on_screen: [this.scene.x + feet.x * view!.camera.zoom, this.scene.y + feet.y * view!.camera.zoom],
      zoom: view!.camera.zoom,
      hud: this.hud.shownValues,
      ...(this.focus.visible ? { focus: [this.focus.x, this.focus.y] } : {}),
      ...(world.heat ? { heat: world.heat } : {}),
      ...(world.trail ? { trail: world.trail } : {}),
      ...(world.fallen ? { fallen: world.fallen } : {}),
      ...(full ? { people, levels: [...world.levels].sort((a, b) => a[0] - b[0]) } : {}),
    };
  }
}
