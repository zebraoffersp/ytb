"""Voice provider adapter (ADR 0010). Off by default: no request is made until provider, model, voice, key and budget are all set.

Usage: python -m cinema.voice --settings <file> --storyboard <file> --out <new folder> [--check]
"""
import argparse
import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import Protocol

from .bundle import sha256, write_json

DIGITS = "zero one two three four five six seven eight nine".split()


class VoiceBlocked(RuntimeError):
    """Narration cannot be recorded with the present settings. Nothing was sent."""


class VoiceError(RuntimeError):
    """The provider did not return usable audio."""


class VoiceProvider(Protocol):
    def synthesize(self, text: str) -> bytes:
        """Return one encoded audio file."""


def _post(url: str, headers: dict, body: dict, timeout: float) -> bytes:
    request = urllib.request.Request(url, json.dumps(body).encode(), headers | {"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        raise VoiceError(f"the provider answered HTTP {exc.code}") from None  # the reply may quote the request, so it is not shown
    except OSError as exc:
        raise VoiceError(f"the provider could not be reached: {type(exc).__name__}") from None


class ElevenLabs:
    BASE = "https://api.elevenlabs.io/v1"

    def __init__(self, settings: dict, key: str):
        self.settings, self.key = settings, key

    def synthesize(self, text: str) -> bytes:
        s = self.settings
        url = f"{s['base_url'] or self.BASE}/text-to-speech/{s['voice']}?output_format=mp3_44100_128"
        return _post(url, {"xi-api-key": self.key}, {"text": text, "model_id": s["model"]}, s["timeout_seconds"])


class OpenAICompatible:
    """Any service with the `/audio/speech` interface; `style` is sent as speaking instructions."""

    BASE = "https://api.openai.com/v1"

    def __init__(self, settings: dict, key: str):
        self.settings, self.key = settings, key

    def synthesize(self, text: str) -> bytes:
        s = self.settings
        body = {"model": s["model"], "voice": s["voice"], "input": text, "response_format": "wav"} | ({"instructions": s["style"]} if s["style"] else {})
        return _post(f"{s['base_url'] or self.BASE}/audio/speech", {"Authorization": f"Bearer {self.key}"}, body, s["timeout_seconds"])


PROVIDERS = {"elevenlabs": ElevenLabs, "openai-compatible": OpenAICompatible}


def spoken(text: str) -> str:
    """Resident numbers are read digit by digit."""
    return re.sub(r"\b0\d\d\b", lambda m: " ".join(DIGITS[int(d)] for d in m[0]), text)


def lines(storyboard: dict) -> dict[str, str]:
    return {s["sentence_id"]: spoken(s["en"]) for scene in storyboard["scenes"] for s in scene["narration"]}


def blockers(settings: dict, characters: int, environment=os.environ) -> list[str]:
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
    return found


def seconds_of(path: Path) -> float:
    command = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]
    return float(subprocess.run(command, capture_output=True, text=True, check=True).stdout)


def record(texts: dict[str, str], provider: VoiceProvider, out: Path) -> dict[str, float]:
    """One mono 48 kHz WAV per sentence, without the silence around it. Returns measured seconds."""
    out.mkdir(parents=True)
    result = {}
    trim = "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.03,areverse,silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.08,areverse"
    for name, text in texts.items():
        target = out / f"{name}.wav"
        run = subprocess.run(["ffmpeg", "-v", "error", "-i", "-", "-af", trim, "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", str(target)], input=provider.synthesize(text), capture_output=True)
        if run.returncode or not target.exists() or (length := seconds_of(target)) < 0.2:
            raise VoiceError(f"{name}: the provider returned no usable audio")
        result[name] = length
    return result


def main() -> int:
    parser = argparse.ArgumentParser(prog="cinema.voice")
    parser.add_argument("--settings", type=Path, required=True)
    parser.add_argument("--storyboard", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--check", action="store_true", help="only report whether recording could start; sends nothing")
    args = parser.parse_args()
    settings = json.loads(args.settings.read_text(encoding="utf-8"))
    texts = lines(json.loads(args.storyboard.read_text(encoding="utf-8")))
    characters = sum(map(len, texts.values()))
    found = blockers(settings, characters)
    print(json.dumps({"status": "BLOCKED" if found else "READY", "sentences": len(texts), "characters": characters, "reasons": found}, indent=1))
    if found or args.check:
        return 2 if found else 0
    if args.out is None:
        parser.error("--out is required to record")
    lengths = record(texts, PROVIDERS[settings["provider"]](settings, os.environ[settings["api_key_env"]]), args.out)
    write_json(args.out / "voice.json", {"provider": settings["provider"], "model": settings["model"], "voice": settings["voice"], "characters": characters,
                                         "sentences": {n: {"text": texts[n], "seconds": s, "sha256": sha256(args.out / f"{n}.wav")} for n, s in lengths.items()}})  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
