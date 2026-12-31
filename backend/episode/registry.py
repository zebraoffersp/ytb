"""The worlds of one episode: every stored run that its manifest names, compared with its database once and then looked up by name."""
import json
from dataclasses import dataclass
from pathlib import Path

from app.persistence.store import RunStore
from story.proof import need

from .manifest import Manifest, ManifestV2, StoredRun, StoredWorld


@dataclass(frozen=True)
class World:
    key: str
    stored: StoredRun | StoredWorld  # as the manifest describes it
    database: Path
    scenario: str
    seed: int
    size: int
    residents: frozenset[str]
    last_tick: int
    start_state_hash: str

    def head(self) -> dict:
        """Which run this is, as written into the storyboard, the cut and the records of a production. Only for manifests of several runs."""
        w = self.stored
        return {"run_id": w.run_id, "label": w.label, "policy_id": w.policy_id, "policy_label": w.policy_label, "engine_version": w.rules, "seed": w.seed, "scenario": self.scenario,
                "population": len(self.residents), "island": w.island, "ticks": w.ticks, "database_sha256": w.database_sha256, "state_hash": w.state_hash, "event_head_hash": w.event_head_hash,
                "start_state_hash": w.start_state_hash}  # fmt: skip


def _open(key: str, stored: StoredRun | StoredWorld, database: Path) -> World:
    """Compares the identity of the run. The chain of its events is checked when the run is read."""
    with RunStore(database) as store:
        present = [r["id"] for r in store.runs()]
        need(stored.run_id in present, f"{key}: the database holds {present}, not the run {stored.run_id}")
        row = store.run(stored.run_id)
        found = (row["state_hash"], row["event_head_hash"], row["engine_version"])
        need(found == (stored.state_hash, stored.event_head_hash, stored.rules), f"{key}: the stored run has {found}")
        config, first = json.loads(row["config_json"]), json.loads(next(store.checkpoints(stored.run_id))["state_json"])
        start = next(iter(store.ticks(stored.run_id)))
    need(start["tick"] == 0, f"{key}: the run does not begin at tick 0")
    if isinstance(stored, StoredWorld):
        found = (config["seed"], [0, row["last_tick"]], start["state_hash"])
        need(found == (stored.seed, stored.ticks, stored.start_state_hash), f"{key}: the stored run has seed, ticks and first state {found}")
    return World(key, stored, database, config["scenario_version"], config["seed"], first["width"], frozenset(n["id"] for n in first["npcs"]), row["last_tick"], start["state_hash"])


def open_worlds(manifest: Manifest, databases: dict[str, Path]) -> dict[str, World]:
    worlds = {key: _open(key, stored, databases[key]) for key, stored in manifest.runs.items()}
    if isinstance(manifest, ManifestV2):
        need(len({(w.size, w.residents, w.scenario, w.last_tick) for w in worlds.values()}) == 1, "the worlds of an episode need the same size, scenario, residents and length")
        starts: dict[str, str] = {}
        for w in worlds.values():
            need(starts.setdefault(w.stored.island, w.start_state_hash) == w.start_state_hash, f"{w.key}: is called the island {w.stored.island}, but its first state is another")
        need(len(set(starts.values())) == len(starts), "one island has two names")
    return worlds
