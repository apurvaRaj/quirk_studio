# Ported from videngine (E:\video_engine_v2) src/videngine/utils/hashing.py at commit
# 173c3a6f5c49debb7c2f19880ce9f794dc597f60. Modified: kept only the plain sha256
# helpers; the canonical-JSON fingerprint comes with the cache keys (M3).
# See docs/provenance.md.
"""SHA-256 helpers."""

from __future__ import annotations

import hashlib
from pathlib import Path

_CHUNK = 1 << 20


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(_CHUNK):
            h.update(chunk)
    return h.hexdigest()
