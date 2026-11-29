"""`studio doctor`: checks the tools and machine this workflow needs.

Each check reports `ok`, `missing` or `unknown` (handover section 12). `unknown`
means "nothing to check against yet" (for example no browser pin before the M2
spike), never a guess. Values that cannot be read are reported, not invented.

The probing helpers (`_run`, `_cpu_model`) are ported from videngine
benchmarks/env_probe.py; see docs/provenance.md.
"""

from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import sys
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, field
from pathlib import Path

import psutil

from .utils.hashing import sha256_file

OK, MISSING, UNKNOWN = "ok", "missing", "unknown"

REPO = Path(__file__).resolve().parents[1]
NODE_MAJOR = 22
GB = 1024**3
# Free space wanted, in GB (handover: 30 to 50 GB for the WSL render cache).
RENDER_CACHE_MIN_GB = 30
STORE_MIN_GB = 20
REPO_MIN_GB = 5
TTS_CANDIDATES = "Kokoro-82M (Apache-2.0), Qwen3-TTS (Apache-2.0), Chatterbox (MIT)"


@dataclass(frozen=True)
class Check:
    name: str
    status: str
    detail: str
    required: bool = True

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class Ctx:
    repo: Path = REPO
    env: Mapping[str, str] = field(default_factory=lambda: dict(os.environ))
    system: str = platform.system()  # "Windows" | "Linux" | "Darwin"


# ---------------------------------------------------------------- helpers

def _run(argv: list[str], timeout: float = 20) -> tuple[int, bytes]:
    """Run a command; (returncode, stdout bytes). (-1, b"") if it cannot start or times out.

    Output goes to a temporary file, not a pipe: on Windows a timed-out child that
    left a grandchild holding the pipe (wsl.exe does this) makes
    `subprocess.run(timeout=...)` block forever while reading.
    """
    import tempfile

    with tempfile.TemporaryFile() as out:
        try:
            p = subprocess.Popen(argv, stdout=out, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        except OSError:
            return -1, b""
        try:
            rc = p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            _kill_tree(p)
            return -1, b""
        out.seek(0)
        return rc, out.read()


def _kill_tree(p: subprocess.Popen) -> None:
    try:
        for child in psutil.Process(p.pid).children(recursive=True):
            child.kill()
    except psutil.Error:
        pass
    p.kill()
    try:
        p.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass


def _first_line(data: bytes) -> str:
    text = data.decode("utf-8", "replace").strip()
    return text.splitlines()[0] if text else ""


def _cpu_model() -> str:
    if sys.platform == "win32":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
                return str(winreg.QueryValueEx(k, "ProcessorNameString")[0]).strip()
        except OSError:
            return platform.processor() or "unreadable"
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.lower().startswith(("model name", "hardware", "cpu model")):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unreadable"


def _free_gb(path: Path) -> tuple[float, Path]:
    """Free space at `path`, or at its nearest existing parent."""
    p = Path(path)
    while not p.exists() and p.parent != p:
        p = p.parent
    return shutil.disk_usage(p).free / GB, p


def _find_tool(ctx: Ctx, env_var: str, name: str) -> str | None:
    explicit = ctx.env.get(env_var)
    if explicit:
        return explicit if Path(explicit).is_file() else None
    return shutil.which(name, path=ctx.env.get("PATH"))


def parse_node_major(version: str) -> int | None:
    m = re.match(r"v?(\d+)\.", version.strip())
    return int(m.group(1)) if m else None


def parse_wsl_list(raw: bytes) -> list[tuple[str, str, int]]:
    """Parse `wsl.exe -l -v` output (UTF-16-LE on Windows) into (name, state, version)."""
    text = raw.decode("utf-16-le", "replace") if b"\x00" in raw else raw.decode("utf-8", "replace")
    text = text.replace("﻿", "").replace("\x00", "")
    rows = []
    for line in text.splitlines()[1:]:  # first line is the NAME/STATE/VERSION header
        parts = line.replace("*", " ").split()
        if len(parts) >= 3 and parts[-1].isdigit():
            rows.append((" ".join(parts[:-2]), parts[-2], int(parts[-1])))
    return rows


def parse_wslconfig(text: str) -> dict[str, str]:
    """Key/values of the [wsl2] section of a .wslconfig file (lower-cased keys)."""
    out: dict[str, str] = {}
    section = ""
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip().lower()
        elif section == "wsl2" and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip().lower()] = v.strip()
    return out


def _verify_files(entries: list[dict], base: Path) -> list[str]:
    """Problems with a list of {"file", "sha256"} entries relative to `base`."""
    problems = []
    for e in entries:
        p = base / e["file"]
        if not p.is_file():
            problems.append(f"{e['file']}: not found")
        elif sha256_file(p) != e["sha256"]:
            problems.append(f"{e['file']}: sha256 mismatch")
    return problems


# ---------------------------------------------------------------- checks

def check_python(ctx: Ctx) -> Check:
    v = sys.version_info
    ok = (v.major, v.minor) >= (3, 12)
    return Check("python", OK if ok else MISSING, f"{platform.python_version()} (need >= 3.12)")


def _check_ff(ctx: Ctx, name: str, env_var: str) -> Check:
    exe = _find_tool(ctx, env_var, name)
    if not exe:
        return Check(name, MISSING, f"not on PATH; install it or set {env_var}")
    rc, out = _run([exe, "-version"])
    if rc != 0:
        return Check(name, MISSING, f"{exe} did not run")
    return Check(name, OK, f"{_first_line(out)} ({exe})")


def check_ffmpeg(ctx: Ctx) -> Check:
    return _check_ff(ctx, "ffmpeg", "QUIRK_FFMPEG")


def check_ffprobe(ctx: Ctx) -> Check:
    return _check_ff(ctx, "ffprobe", "QUIRK_FFPROBE")


def check_node(ctx: Ctx) -> Check:
    exe = _find_tool(ctx, "QUIRK_NODE", "node")
    if not exe:
        return Check("node", MISSING, f"not on PATH; need Node {NODE_MAJOR}")
    rc, out = _run([exe, "--version"])
    version = _first_line(out)
    major = parse_node_major(version) if rc == 0 else None
    if major != NODE_MAJOR:
        return Check("node", MISSING, f"found {version or 'unreadable version'}; need Node {NODE_MAJOR}")
    return Check("node", OK, f"{version} ({exe})")


def check_browser(ctx: Ctx) -> Check:
    """The pinned browser build (renderer/browser-pin.json, written by the M2 spike).

    Pin format: {"build": "...", "<system lower-case>": {"sha256": "..."}}.
    The binary is given by QUIRK_CHROME.
    """
    pin_path = ctx.repo / "renderer" / "browser-pin.json"
    if not pin_path.is_file():
        return Check("browser", UNKNOWN, "no browser pin yet (set by the M2 capture spike)")
    pin = json.loads(pin_path.read_text(encoding="utf-8"))
    want = pin.get(ctx.system.lower(), {}).get("sha256")
    if not want:
        return Check("browser", UNKNOWN, f"pin {pin.get('build')} has no entry for {ctx.system}")
    exe = ctx.env.get("QUIRK_CHROME")
    if not exe or not Path(exe).is_file():
        return Check("browser", MISSING, f"set QUIRK_CHROME to the pinned build {pin.get('build')}")
    if sha256_file(Path(exe)) != want:
        return Check("browser", MISSING, f"{exe} does not match the pinned build {pin.get('build')}")
    return Check("browser", OK, f"pinned build {pin.get('build')} ({exe})")


def check_fonts(ctx: Ctx) -> Check:
    """Bundled fonts (renderer/fonts/fonts.json: {"fonts": [{"file", "sha256"}]})."""
    manifest = ctx.repo / "renderer" / "fonts" / "fonts.json"
    if not manifest.is_file():
        return Check("fonts", UNKNOWN, "no bundled fonts yet (added in the M2 spike)")
    fonts = json.loads(manifest.read_text(encoding="utf-8")).get("fonts", [])
    problems = _verify_files(fonts, manifest.parent)
    if problems:
        return Check("fonts", MISSING, "; ".join(problems))
    return Check("fonts", OK, f"{len(fonts)} bundled font file(s) verified")


def check_tts(ctx: Ctx) -> Check:
    """The chosen voice (channel/voice.json, written after the M5 bake-off).

    Format: {"model", "licence", "files": [{"file", "sha256"}]}, files relative
    to QUIRK_TTS_MODELS.
    """
    cfg_path = ctx.repo / "channel" / "voice.json"
    if not cfg_path.is_file():
        return Check("tts", UNKNOWN,
                     f"voice not chosen yet (M5 bake-off). Candidates: {TTS_CANDIDATES}; re-check licences at setup")
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    base = ctx.env.get("QUIRK_TTS_MODELS")
    if not base:
        return Check("tts", MISSING, f"{cfg.get('model')}: set QUIRK_TTS_MODELS to the model folder")
    problems = _verify_files(cfg.get("files", []), Path(base))
    if problems:
        return Check("tts", MISSING, f"{cfg.get('model')}: " + "; ".join(problems))
    return Check("tts", OK, f"{cfg.get('model')} ({cfg.get('licence')}), model files verified")


def _is_wsl() -> bool:
    try:
        return "microsoft" in Path("/proc/sys/kernel/osrelease").read_text().lower()
    except OSError:
        return False


def check_wsl2(ctx: Ctx, run: Callable[[list[str]], tuple[int, bytes]] = _run) -> Check:
    if ctx.system == "Linux":
        if _is_wsl():
            return Check("wsl2", OK, f"running inside WSL2 ({platform.release()})")
        return Check("wsl2", OK, "native Linux: renders here directly, WSL2 not needed")
    if ctx.system != "Windows":
        return Check("wsl2", UNKNOWN, f"{ctx.system}: final renders need Linux (WSL2 or native)")
    if not shutil.which("wsl.exe", path=ctx.env.get("PATH")):
        return Check("wsl2", MISSING, "wsl.exe not found; final renders fall back to screenshot mode")
    rc, out = run(["wsl.exe", "-l", "-v"])
    distros = [d for d in parse_wsl_list(out) if d[2] == 2]
    if not distros:
        return Check("wsl2", MISSING,
                     "no WSL2 distribution installed (want Ubuntu); final renders fall back to screenshot mode")
    names = ", ".join(f"{n} ({s})" for n, s, _ in distros)
    return Check("wsl2", OK, f"WSL2 distribution(s): {names}")


def check_wslconfig(ctx: Ctx) -> Check:
    """%USERPROFILE%\\.wslconfig: about 75% of RAM and all cores but one for WSL."""
    if ctx.system != "Windows":
        return Check("wslconfig", OK, "not applicable on this OS", required=False)
    ram_gb = psutil.virtual_memory().total / GB
    cores = psutil.cpu_count(logical=True) or 1
    want = f"memory={int(ram_gb * 0.75)}GB, processors={max(cores - 1, 1)}"
    home = ctx.env.get("USERPROFILE") or str(Path.home())
    path = Path(home) / ".wslconfig"
    if not path.is_file():
        return Check("wslconfig", MISSING, f"no {path}; recommended [wsl2] {want}", required=False)
    cfg = parse_wslconfig(path.read_text(encoding="utf-8", errors="replace"))
    have = f"memory={cfg.get('memory', 'default')}, processors={cfg.get('processors', 'default')}"
    return Check("wslconfig", OK, f"{have} (recommended {want})", required=False)


def check_git_lfs(ctx: Ctx) -> Check:
    rc, out = _run(["git", "lfs", "version"])
    if rc != 0:
        return Check("git-lfs", MISSING, "git lfs is not installed (host and theme images live in LFS)")
    return Check("git-lfs", OK, _first_line(out))


def check_machine(ctx: Ctx) -> Check:
    cores = psutil.cpu_count(logical=True) or 1
    ram = psutil.virtual_memory().total / GB
    return Check("machine", OK,
                 f"{_cpu_model()}; {cores} logical cores, {ram:.1f} GB RAM; render workers <= {max(cores - 1, 1)}",
                 required=False)


def default_store(ctx: Ctx) -> Path:
    """Content-addressed asset store: QUIRK_STORE, else <repo parent>/quirk_studio_store."""
    return Path(ctx.env.get("QUIRK_STORE") or (ctx.repo.parent / "quirk_studio_store"))


def default_render_cache(ctx: Ctx) -> Path:
    """Render cache on the Linux filesystem: QUIRK_CACHE, else ~/.quirk."""
    return Path(ctx.env.get("QUIRK_CACHE") or (Path.home() / ".quirk"))


def _disk_check(name: str, path: Path, min_gb: float, note: str = "") -> Check:
    try:
        free, measured = _free_gb(path)
    except OSError as e:
        return Check(name, UNKNOWN, f"{path}: {e}")
    where = str(path) if measured == path else f"{path} (not created yet; measured at {measured})"
    status = OK if free >= min_gb else MISSING
    return Check(name, status, f"{free:.0f} GB free at {where}; want >= {min_gb} GB{note}")


def check_disk(ctx: Ctx) -> list[Check]:
    out = [_disk_check("disk-repo", ctx.repo, REPO_MIN_GB)]
    if ctx.system == "Windows":
        out.append(_disk_check("disk-store", default_store(ctx), STORE_MIN_GB, " (asset store; no backup yet)"))
    else:
        out.append(_disk_check("disk-render-cache", default_render_cache(ctx), RENDER_CACHE_MIN_GB))
    return out


CHECKS: list[Callable[[Ctx], Check | list[Check]]] = [
    check_python, check_ffmpeg, check_ffprobe, check_node, check_browser, check_fonts,
    check_tts, check_wsl2, check_wslconfig, check_git_lfs, check_machine, check_disk,
]


def run_checks(ctx: Ctx | None = None) -> list[Check]:
    ctx = ctx or Ctx()
    results: list[Check] = []
    for fn in CHECKS:
        try:
            r = fn(ctx)
        except Exception as e:  # a broken check must not hide the others
            r = Check(fn.__name__.removeprefix("check_"), UNKNOWN, f"check failed: {type(e).__name__}: {e}")
        results.extend(r if isinstance(r, list) else [r])
    return results


def format_table(checks: list[Check]) -> str:
    width = max(len(c.name) for c in checks)
    lines = [f"{c.status:<8} {c.name:<{width}}  {c.detail}" + ("" if c.required else "  [optional]")
             for c in checks]
    missing = [c.name for c in checks if c.required and c.status == MISSING]
    lines.append("")
    lines.append(f"required checks missing: {', '.join(missing)}" if missing else "no required check is missing")
    return "\n".join(lines)
