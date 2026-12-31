"""Voice provider adapter (ADR 0010). Off by default: no request is made until provider, model, voice, key and budget are all set.

Usage: python -m cinema.voice --settings <file> --storyboard <file> <one of the steps below>
  --check         what is missing on this machine; sends nothing
  --account       plan, commercial licence and possible voices; sends the key but no text, and costs no characters
  --sample        records the opening scene only
  --out <folder>  records everything that is not recorded yet, and writes the folder that cinema.produce reads

The settings can name a `script_lock`: then only the storyboard with the locked checksum is accepted.
They can hold `seeds`, a seed of its own for a sentence that has to be recorded again. The words stay the same, and the characters count against the same budget.
Original audio and the ledger of all requests live in --store. A sentence that is stored there is never requested again.
"""
import argparse
import base64
import copy
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import wave
from array import array
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol

from .bundle import sha256, write_json

ROOT = Path(__file__).resolve().parents[2]
STORE = ROOT / "artifacts" / "vs3" / "voice"
DIGITS = "zero one two three four five six seven eight nine".split()
RATE = 48000
QUIET = 32768 * 10 ** (-50 / 20)
STITCH_SECONDS = 25 * 60  # the provider accepts earlier request IDs for 30 minutes
MAX_SPEED = 1.1  # the user does not want the voice rushed to fit the length


class VoiceBlocked(RuntimeError):
    """Narration cannot be recorded with the present settings or account."""


class VoiceError(RuntimeError):
    """The provider did not return usable audio."""


@dataclass
class Speech:
    audio: bytes
    request_id: str | None = None
    billed: str | None = None
    starts: list[float] | None = None  # start second of every character of the text that was sent


class VoiceProvider(Protocol):
    def synthesize(self, text: str, previous: list[str]) -> Speech:
        """Read one text. `previous` holds the request IDs of the sentences before it."""


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):  # the key must not follow a redirect to another host
        return None


urlopen = urllib.request.build_opener(_NoRedirect).open


def _send(url: str, headers: dict, body: dict | None, timeout: float) -> tuple[bytes, dict]:
    if not url.startswith("https://"):
        raise VoiceBlocked("the provider address must use https")
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data, headers | {"Content-Type": "application/json"}, method="GET" if body is None else "POST")
    try:
        with urlopen(request, timeout=timeout) as response:
            return response.read(), {k.lower(): v for k, v in response.headers.items()}
    except urllib.error.HTTPError as exc:
        raise VoiceError(f"the provider answered HTTP {exc.code}") from None  # the reply may quote the request, so it is not shown
    except OSError as exc:
        raise VoiceError(f"the provider could not be reached: {type(exc).__name__}") from None


class ElevenLabs:
    BASE = "https://api.elevenlabs.io"

    def __init__(self, settings: dict, key: str):
        self.settings, self.key = settings, key

    def _call(self, path: str, body: dict | None = None) -> tuple[dict, dict]:
        raw, headers = _send((self.settings["base_url"] or self.BASE) + path, {"xi-api-key": self.key}, body, self.settings["timeout_seconds"])
        return json.loads(raw), headers

    def synthesize(self, text: str, previous: list[str]) -> Speech:
        s = self.settings
        body = {"text": text, "model_id": s["model"], "voice_settings": s["voice_settings"], "seed": s["seed"]}
        if previous:
            body["previous_request_ids"] = previous[-3:]
        reply, headers = self._call(f"/v1/text-to-speech/{urllib.parse.quote(s['voice'], safe='')}/with-timestamps?output_format={s['output_format']}", body)
        times = reply.get("alignment") or {}
        starts = times.get("character_start_times_seconds") if "".join(times.get("characters", [])) == text else None
        return Speech(base64.b64decode(reply["audio_base64"]), headers.get("request-id"), headers.get("character-cost"), starts)

    def account(self) -> dict:
        """Only the fields the licence and the budget depend on; invoices and personal data are dropped."""
        reply, _ = self._call("/v1/user/subscription")
        return {k: reply.get(k) for k in ("tier", "status", "character_count", "character_limit", "max_credit_limit_extension", "current_overage")}

    def voices(self) -> list[dict]:
        found, token = [], None
        while True:
            reply, _ = self._call("/v2/voices?" + urllib.parse.urlencode({"page_size": 100} | ({"next_page_token": token} if token else {})))
            found += reply["voices"]
            token = reply.get("next_page_token")
            if not reply.get("has_more") or not token:
                return [_voice(v) for v in found]


    def library_voice(self, voice_id: str) -> dict | None:
        """A public library voice that is not added to the account; paid plans may use it by its ID."""
        reply, _ = self._call("/v1/shared-voices?" + urllib.parse.urlencode({"page_size": 5, "search": voice_id}))
        found = next((v for v in reply["voices"] if v["voice_id"] == voice_id), None)
        return found and _voice(found | {"labels": {k: found.get(k) for k in ("accent", "gender", "age", "descriptive", "use_case")}, "sharing": found})


def _voice(v: dict) -> dict:
    sharing = v.get("sharing") or {}
    return {k: v.get(k) for k in ("voice_id", "name", "category", "labels", "description", "preview_url")} | {"rate": sharing.get("rate"), "fiat_rate": sharing.get("fiat_rate")}


class OpenAICompatible:
    """Any service with the `/audio/speech` interface; `style` is sent as speaking instructions. It cannot report a licence."""

    BASE = "https://api.openai.com/v1"

    def __init__(self, settings: dict, key: str):
        self.settings, self.key = settings, key

    def synthesize(self, text: str, previous: list[str]) -> Speech:
        s = self.settings
        body = {"model": s["model"], "voice": s["voice"], "input": text, "response_format": "wav"} | ({"instructions": s["style"]} if s["style"] else {})
        return Speech(_send(f"{s['base_url'] or self.BASE}/audio/speech", {"Authorization": f"Bearer {self.key}"}, body, s["timeout_seconds"])[0])


PROVIDERS = {"elevenlabs": ElevenLabs, "openai-compatible": OpenAICompatible}


def spoken(text: str) -> str:
    """Resident numbers are read digit by digit."""
    return re.sub(r"\b0\d\d\b", lambda m: " ".join(DIGITS[int(d)] for d in m[0]), text)


def lines(storyboard: dict) -> dict[str, str]:
    return {s["sentence_id"]: spoken(s["en"]) for scene in storyboard["scenes"] for s in scene["narration"]}


def blockers(settings: dict, characters: int, environment=os.environ) -> list[str]:
    """What is missing on this machine. Characters already used are checked by the ledger before every request."""
    found = []
    if not settings["enabled"]:
        found.append("voice is disabled in the settings")
    if settings["provider"] not in PROVIDERS:
        found.append("no provider is chosen")
    found += [f"no {k} is chosen" for k in ("model", "voice") if not settings[k]]
    if not environment.get(settings["api_key_env"]):
        found.append(f"environment variable {settings['api_key_env']} is not set")
    if settings["budget"]["max_characters"] < characters:
        found.append(f"the budget of {settings['budget']['max_characters']} characters is below the {characters} needed")
    if settings["voice_settings"].get("speed", 1.0) > MAX_SPEED:
        found.append(f"a speaking speed above {MAX_SPEED} is not allowed")
    return found


def lock_blockers(settings: dict, storyboard: Path, root: Path = ROOT) -> list[str]:
    """Voice is made only for the script that was approved and locked."""
    if not settings.get("script_lock"):
        return []
    path = root / settings["script_lock"]
    if not path.exists():
        return ["the script is not locked"]
    lock = json.loads(path.read_text(encoding="utf-8"))
    spoken_text = "\n".join(lines(json.loads(storyboard.read_text(encoding="utf-8"))).values())
    same = lock["files"].get(lock["storyboard"]) == sha256(storyboard) and lock["spoken_text_sha256"] == hashlib.sha256(spoken_text.encode()).hexdigest()
    return [] if same else ["the storyboard is not the locked script"]


def account_blockers(account: dict, voice: dict | None, characters: int, purpose: str) -> list[str]:
    """Licence, quota and voice. An answer that is missing blocks as well."""
    found = []
    if purpose == "commercial" and (account["status"] != "active" or account["tier"] in (None, "", "free")):
        found.append(f"plan {account['tier']} with status {account['status']} gives no confirmed commercial licence")
    if account["character_count"] is None or account["character_limit"] is None:
        found.append("the account did not report its remaining characters")
    elif account["character_limit"] - account["character_count"] < characters:
        found.append("the characters left in the plan are not enough; going on could cause overage charges")
    if voice is None:
        found.append("the chosen voice is not in this account or in the public library")
    else:
        if voice["category"] == "premade":
            found.append("the provider ends its default voices on 2026-12-31, so they can not be the voice of a series")
        elif voice["category"] not in ("professional", "high_quality"):
            found.append(f"a voice of category {voice['category']} is not a stock voice")
        if "american" not in str((voice["labels"] or {}).get("accent", "")).lower():
            found.append("the voice is not labelled American")
        if voice["rate"] not in (None, 1, 1.0) or voice["fiat_rate"] is not None:
            found.append("the voice has a price of its own")
    return found


class Ledger:
    """Every request is written down before it is sent and counts against the budget, also when it fails."""

    def __init__(self, path: Path, budget: dict):
        self.path, self.budget = path, budget

    def entries(self) -> list[dict]:
        return [json.loads(x) for x in self.path.read_text(encoding="utf-8").splitlines()] if self.path.exists() else []

    def characters(self) -> int:
        return sum(e["characters"] for e in self.entries() if e["kind"] == "request")

    def cost(self, characters: int) -> float:
        return characters * self.budget["usd_per_1000_characters"] / 1000

    def check(self, characters: int) -> None:
        total = self.characters() + characters
        if total > self.budget["max_characters"]:
            raise VoiceBlocked(f"{total} characters would exceed the budget of {self.budget['max_characters']}")
        if self.cost(total) > self.budget["max_cost_usd"] + 1e-9:
            raise VoiceBlocked(f"{self.cost(total):.3f} USD would exceed the budget of {self.budget['max_cost_usd']} USD")

    def write(self, kind: str, **entry) -> None:
        with self.path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps({"kind": kind, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")} | entry) + "\n")
            f.flush()
            os.fsync(f.fileno())


@contextmanager
def _alone(store: Path):
    """Two recordings at once could pass the budget check together."""
    store.mkdir(parents=True, exist_ok=True)
    lock = store / "recording.lock"
    try:
        lock.open("x").close()
    except FileExistsError:
        raise VoiceBlocked(f"another recording is running, or one was interrupted; if none is running, delete {lock}") from None
    try:
        yield
    finally:
        lock.unlink()


def identity(settings: dict, text: str) -> str:
    parts = {k: settings[k] for k in ("provider", "model", "voice", "style", "voice_settings", "seed", "output_format", "purpose")} | {"text": text}
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


def for_sentence(settings: dict, name: str) -> dict:
    """The settings of one sentence: those of the episode, or with the seed of its new recording."""
    return settings | {"seed": settings["seeds"][name]} if name in settings.get("seeds", {}) else settings


def fetch(texts: dict[str, str], provider: VoiceProvider, settings: dict, store: Path) -> dict[str, dict]:
    """Original audio of every sentence: from the store when it is there, otherwise one request. A failure stops; nothing is retried by itself."""
    with _alone(store):
        ledger, result, previous = Ledger(store / "ledger.jsonl", settings["budget"]), {}, []
        ledger.check(sum(len(t) for n, t in texts.items() if not (store / f"{identity(for_sentence(settings, n), t)}.json").exists()))
        for name, text in texts.items():
            mine = for_sentence(settings, name)
            key = identity(mine, text)
            note, audio = store / f"{key}.json", store / f"{key}.audio"
            if not note.exists():
                ledger.check(len(text))
                ledger.write("request", sentence=name, characters=len(text), identity=key)
                speaker = provider
                if mine is not settings:
                    speaker = copy.copy(provider)
                    speaker.settings = mine
                speech = speaker.synthesize(text, [i for t, i in previous if time.time() - t < STITCH_SECONDS])
                audio.write_bytes(speech.audio)
                write_json(note, {"sentence": name, "text": text, "sha256": sha256(audio), "request_id": speech.request_id, "billed": speech.billed, "starts": speech.starts, "recorded": time.time()})
                ledger.write("received", sentence=name, identity=key, billed=speech.billed, sha256=sha256(audio))
            found = json.loads(note.read_text(encoding="utf-8"))
            if found["text"] != text or found["sha256"] != sha256(audio):
                raise VoiceError(f"{name}: the stored audio was changed")
            if found["request_id"]:
                previous.append((found["recorded"], found["request_id"]))
            result[name] = found | {"file": audio.name}
        return result


def seconds_of(path: Path) -> float:
    command = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]
    return float(subprocess.run(command, capture_output=True, text=True, check=True).stdout)


def trim(source: Path, target: Path) -> dict:
    """48 kHz mono WAV without the silence around the speech. Returns its length, what was cut in front, and the original peak."""
    run = subprocess.run(["ffmpeg", "-v", "error", "-i", str(source), "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"], capture_output=True)
    samples = array("h", run.stdout[: len(run.stdout) // 2 * 2])
    step = RATE // 100
    loud = [i for i in range(0, len(samples), step) if math.sqrt(sum(x * x for x in samples[i : i + step]) / len(samples[i : i + step])) > QUIET]
    if run.returncode or not loud or loud[-1] - loud[0] < 0.2 * RATE:
        raise VoiceError(f"{target.stem}: the provider returned no usable audio")
    first, last = max(0, loud[0] - int(0.03 * RATE)), min(len(samples), loud[-1] + step + int(0.08 * RATE))
    with wave.open(str(target), "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", ""))
        out.writeframes(samples[first:last].tobytes())
    peak = max(map(abs, samples))
    return {"seconds": (last - first) / RATE, "cut_in_front": first / RATE, "peak_dbfs": round(20 * math.log10(peak / 32768), 2),
            "full_scale_samples": sum(abs(x) >= 32767 for x in samples), "ends_abruptly": loud[-1] + step >= len(samples)}  # fmt: skip


def prepare(originals: dict[str, dict], store: Path, out: Path) -> dict[str, dict]:
    out.mkdir(parents=True)
    result = {}
    for name, found in originals.items():
        cut = trim(store / found["file"], out / f"{name}.wav")
        starts = found["starts"] and [max(0.0, round(t - cut["cut_in_front"], 4)) for t in found["starts"]]
        result[name] = {"text": found["text"], "original": found["file"], "original_sha256": found["sha256"], "sha256": sha256(out / f"{name}.wav"), "starts": starts} | cut
    return result


def main() -> int:
    parser = argparse.ArgumentParser(prog="cinema.voice")
    parser.add_argument("--settings", type=Path, required=True)
    parser.add_argument("--storyboard", type=Path, required=True)
    parser.add_argument("--store", type=Path, default=STORE)
    step = parser.add_mutually_exclusive_group(required=True)
    step.add_argument("--check", action="store_true")
    step.add_argument("--account", action="store_true")
    step.add_argument("--sample", action="store_true")
    step.add_argument("--out", type=Path)
    args = parser.parse_args()
    settings = json.loads(args.settings.read_text(encoding="utf-8"))
    texts = lines(json.loads(args.storyboard.read_text(encoding="utf-8")))
    try:
        return _run(args, settings, texts)
    except (VoiceBlocked, VoiceError) as exc:
        print(f"{'BLOCKED' if isinstance(exc, VoiceBlocked) else 'FAILED'}: {exc}", file=sys.stderr)
        return 2


def _run(args, settings: dict, texts: dict[str, str]) -> int:
    ledger = Ledger(args.store / "ledger.jsonl", settings["budget"])
    total = sum(map(len, texts.values()))
    found = [b for b in blockers(settings, total) if not (args.account and b == "no voice is chosen")] + lock_blockers(settings, args.storyboard)
    if found or args.check:
        print(json.dumps({"status": "BLOCKED" if found else "READY", "sentences": len(texts), "characters": total, "characters_used": ledger.characters(), "reasons": found}, indent=1))
        return 2 if found else 0
    provider = PROVIDERS[settings["provider"]](settings, os.environ[settings["api_key_env"]])
    if not hasattr(provider, "account"):
        raise VoiceBlocked("this provider cannot confirm a licence")
    account, voices = provider.account(), provider.voices()
    chosen = next((v for v in voices if v["voice_id"] == settings["voice"]), None)
    if chosen is None and settings["voice"] and hasattr(provider, "library_voice"):
        chosen = provider.library_voice(settings["voice"])
    wanted = {n: t for n, t in texts.items() if n.startswith("S01-")} if args.sample else texts
    missing = sum(len(t) for n, t in wanted.items() if not (args.store / f"{identity(for_sentence(settings, n), t)}.json").exists())
    problems = account_blockers(account, chosen, missing, settings["purpose"])
    report = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "account": account, "purpose": settings["purpose"], "voice": chosen, "problems": problems}
    if args.account:
        stock = [v for v in voices if not account_blockers(account | {"status": "active", "tier": "paid"}, v, 0, "personal")]
        print(json.dumps(report | {"characters_used": ledger.characters(), "possible_voices": stock}, indent=1))
        return 2 if problems else 0
    if problems:
        raise VoiceBlocked("; ".join(problems))
    originals = fetch(wanted, provider, settings, args.store)
    out = args.out or args.store / f"sample_{identity(settings, '')[:12]}"
    if args.sample and out.exists():
        print(f"the sample is already in {out}")
        return 0
    sentences = prepare(originals, args.store, out)
    write_json(out / "voice.json", {k: settings[k] for k in ("provider", "model", "voice", "style", "voice_settings", "seed", "output_format")} | ({"seeds": settings["seeds"]} if settings.get("seeds") else {}) | {
        "voice_name": chosen["name"], "voice_category": chosen["category"], "licence": report, "characters": sum(map(len, wanted.values())),
        "characters_used_in_total": ledger.characters(), "highest_cost_usd": round(ledger.cost(ledger.characters()), 4), "sentences": sentences})  # fmt: skip
    if args.sample:
        speed = sum(s["seconds"] for s in sentences.values()) / sum(len(s["text"]) for s in sentences.values())
        print(json.dumps({"folder": str(out), "characters_used": ledger.characters(), "expected_seconds_of_speech": round(speed * total, 1)}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
