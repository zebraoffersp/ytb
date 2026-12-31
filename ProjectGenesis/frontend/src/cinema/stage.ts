import { Application, Container, Graphics, Sprite } from "pixi.js";
import { fromIso, iso } from "./art";
import { sceneAt, type Cut } from "./cut";
import { Hud, textDetail } from "./hud";
import { Replay } from "./replay";
import { thumbnailView, viewAt, type View } from "./view";
import { glowTexture, spotlight, World } from "./world";

const SEA = 0x155b72;
/** Light by hour of the simulated day. The simulation has hours but no light, so this is staging. */
const LIGHT: [number, number][] = [[0, 0x9bb2de], [4, 0xa5bae2], [6, 0xebd0ba], [8, 0xfffaf0], [16, 0xfff6e2], [18, 0xffd1a3], [20, 0xb3bce0], [24, 0x9bb2de]];

function lightAt(hour: number): number {
  const i = LIGHT.findIndex(([h]) => h > hour) || 1;
  const [[a, from], [b, to]] = [LIGHT[i - 1], LIGHT[i]];
  const u = (hour - a) / (b - a);
  const part = (shift: number) => Math.round(((from >> shift) & 255) * (1 - u) + ((to >> shift) & 255) * u) << shift;
  return part(16) | part(8) | part(0);
}

const DIP = 0.72; // darkest moment between two worlds; the text stays readable

/** Everything that is drawn of one run. Worlds share no object that holds a value, so nothing of one can stay in another. */
type Drawn = { replay: Replay; world: World; hud: Hud };

export class Stage {
  readonly app = new Application();
  private readonly sets = new Map<string, Drawn>();
  private set!: Drawn;
  private readonly scene = new Container();
  private readonly light = new Graphics();
  private readonly fade = new Graphics();
  private readonly dip = new Graphics();
  private readonly focus = new Sprite(spotlight());
  private view: View | null = null;

  /** One replay, or several by the name of their world with the text that says which one it is. */
  constructor(private readonly source: Replay | Record<string, { replay: Replay; name: string; label: string; policy: string }>, readonly width: number, readonly height: number, private readonly size?: "large" | "contextual") {}

  get replay() {
    return this.set.replay;
  }
  get world() {
    return this.set.world;
  }
  get hud() {
    return this.set.hud;
  }

  /** The moment of a cut, seen in the world of its scene. */
  viewAt(cut: Cut, seconds: number): View {
    return viewAt(this.of(sceneAt(cut, seconds).world).replay, cut, seconds);
  }
  thumbnail(cut: Cut, candidate?: number): View {
    const shown = candidate === undefined ? cut.thumbnail : cut.thumbnail_candidates![candidate];
    return thumbnailView(this.of(shown.world).replay, cut, shown);
  }

  private of(world?: string): Drawn {
    const found = world === undefined ? [...this.sets.values()][0] : this.sets.get(world);
    if (!found) throw new Error(`There is no world ${world}`);
    return found;
  }

  async start(host: HTMLElement) {
    await Promise.all(["500", "600", "700"].map((w) => document.fonts.load(`${w} 40px Inter`)));
    await this.app.init({ width: this.width, height: this.height, background: SEA, antialias: true, autoStart: false, preference: "webgl", preserveDrawingBuffer: true });
    host.appendChild(this.app.canvas);
    textDetail(!!this.size);
    const worlds = this.source instanceof Replay ? { "": { replay: this.source, name: undefined, label: "", policy: "" } } : this.source;
    const labels = Object.fromEntries(Object.entries(worlds).map(([key, w]) => [key, w.label]));
    const policies = Object.fromEntries(Object.entries(worlds).map(([key, w]) => [key, w.policy]));
    for (const [key, { replay, name }] of Object.entries(worlds)) this.sets.set(key, { replay, world: new World(replay), hud: new Hud(replay, this.width, this.height, this.size, name, labels, key, policies) });
    this.set = this.of();
    const huds = new Container();
    for (const { world, hud } of this.sets.values()) {
      this.scene.addChild(world);
      huds.addChild(hud);
    }
    this.light.rect(0, 0, this.width, this.height).fill(0xffffff);
    this.light.blendMode = "multiply";
    const vignette = new Sprite(glowTexture("rgba(4,12,20,0)", "rgba(4,12,20,0.62)", 0.62));
    vignette.anchor.set(0.5);
    vignette.position.set(this.width / 2, this.height / 2);
    vignette.setSize(this.width * 1.3, this.height * 1.42);
    this.fade.rect(0, 0, this.width, this.height).fill(0x000000);
    this.focus.anchor.set(0.5);
    this.focus.setSize(4 * this.width);
    this.dip.rect(0, 0, this.width, this.height).fill(0x04080c);
    this.app.stage.addChild(this.scene, this.light, vignette, this.focus, this.dip, huds, this.fade);
  }

  draw(view: View) {
    this.view = view;
    this.set = this.of(view.world);
    for (const s of this.sets.values()) s.world.visible = s.hud.visible = s === this.set;
    this.dip.visible = !!view.dip;
    this.dip.alpha = DIP * (view.dip ?? 0);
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
      this.focus.alpha = view.focus * (view.world === undefined ? 1 : 0.7); // enough to lead the eye; the picture around stays readable on a phone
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
      ...(view!.world === undefined ? {} : { world: view!.world, run_id: this.replay.bundle.run_id }),
      ...(this.focus.visible ? { focus: [this.focus.x, this.focus.y] } : {}),
      ...(world.heat ? { heat: world.heat } : {}),
      ...(world.trail ? { trail: world.trail } : {}),
      ...(world.fallen ? { fallen: world.fallen } : {}),
      ...(world.signs.length ? { signs: world.signs } : {}),
      ...(full ? { people, levels: [...world.levels].sort((a, b) => a[0] - b[0]) } : {}),
    };
  }
}
