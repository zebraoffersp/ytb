"""Canonical JSON and SHA256 (docs/02-SIMULATION.md, Determinism)."""
import hashlib
import json

GENESIS_HASH = "0" * 64


def canonical_bytes(value: object) -> bytes:
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return text.encode("utf-8")


def digest(value: object) -> str:
    return hashlib.sha256(canonical_bytes(value)).hexdigest()


def chain(prev_hash: str, event_core: dict) -> str:
    return hashlib.sha256(bytes.fromhex(prev_hash) + canonical_bytes(event_core)).hexdigest()
