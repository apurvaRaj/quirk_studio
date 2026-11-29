import json
from pathlib import Path

import pytest

from studio import cli, doctor
from studio.doctor import MISSING, OK, UNKNOWN, Ctx
from studio.utils.hashing import sha256_file

STATUSES = {OK, MISSING, UNKNOWN}


def _ctx(tmp_path: Path, system: str = "Linux", **env: str) -> Ctx:
    return Ctx(repo=tmp_path, env={"PATH": "", **env}, system=system)


def test_parse_node_major():
    assert doctor.parse_node_major("v22.19.0") == 22
    assert doctor.parse_node_major("v20.1.0\n") == 20
    assert doctor.parse_node_major("garbage") is None


def test_parse_wsl_list_utf16():
    text = "  NAME            STATE           VERSION\r\n* Ubuntu-24.04    Running         2\r\n  Legacy  Stopped  1\r\n"
    rows = doctor.parse_wsl_list(text.encode("utf-16-le"))
    assert rows == [("Ubuntu-24.04", "Running", 2), ("Legacy", "Stopped", 1)]


def test_parse_wsl_list_no_distros():
    msg = "Windows Subsystem for Linux has no installed distributions.\r\nUse 'wsl.exe --list --online'\r\n"
    assert doctor.parse_wsl_list(msg.encode("utf-16-le")) == []


def test_wsl2_on_windows(tmp_path, monkeypatch):
    monkeypatch.setattr(doctor.shutil, "which", lambda name, path=None: "wsl.exe")
    ctx = _ctx(tmp_path, system="Windows")
    none = "no installed distributions.\r\n".encode("utf-16-le")
    assert doctor.check_wsl2(ctx, run=lambda argv: (0, none)).status == MISSING
    v2 = "NAME STATE VERSION\r\n* Ubuntu Running 2\r\n".encode("utf-16-le")
    c = doctor.check_wsl2(ctx, run=lambda argv: (0, v2))
    assert c.status == OK and "Ubuntu" in c.detail


def test_parse_wslconfig():
    cfg = doctor.parse_wslconfig("[other]\nmemory=1GB\n[wsl2]\nmemory = 12GB  # note\nprocessors=7\n")
    assert cfg == {"memory": "12GB", "processors": "7"}


def test_browser_unknown_without_pin(tmp_path):
    assert doctor.check_browser(_ctx(tmp_path)).status == UNKNOWN


def test_browser_pin_match_and_mismatch(tmp_path):
    exe = tmp_path / "chrome-headless-shell"
    exe.write_bytes(b"pinned build bytes")
    (tmp_path / "renderer").mkdir()
    pin = {"build": "1.2.3", "linux": {"sha256": sha256_file(exe)}}
    (tmp_path / "renderer" / "browser-pin.json").write_text(json.dumps(pin))
    assert doctor.check_browser(_ctx(tmp_path, QUIRK_CHROME=str(exe))).status == OK
    assert doctor.check_browser(_ctx(tmp_path)).status == MISSING  # QUIRK_CHROME not set
    exe.write_bytes(b"some other build")
    c = doctor.check_browser(_ctx(tmp_path, QUIRK_CHROME=str(exe)))
    assert c.status == MISSING and "does not match" in c.detail


def test_fonts_manifest(tmp_path):
    fonts = tmp_path / "renderer" / "fonts"
    fonts.mkdir(parents=True)
    assert doctor.check_fonts(_ctx(tmp_path)).status == UNKNOWN
    (fonts / "a.woff2").write_bytes(b"font")
    entry = {"file": "a.woff2", "sha256": sha256_file(fonts / "a.woff2")}
    (fonts / "fonts.json").write_text(json.dumps({"fonts": [entry, {"file": "b.woff2", "sha256": "0" * 64}]}))
    c = doctor.check_fonts(_ctx(tmp_path))
    assert c.status == MISSING and "b.woff2: not found" in c.detail


def test_tts_unknown_before_bakeoff(tmp_path):
    c = doctor.check_tts(_ctx(tmp_path))
    assert c.status == UNKNOWN and "Kokoro-82M" in c.detail


def test_missing_tool_reports_missing(tmp_path):
    ctx = _ctx(tmp_path)  # empty PATH
    assert doctor.check_ffmpeg(ctx).status == MISSING
    assert doctor.check_node(ctx).status == MISSING
    assert doctor.check_ffmpeg(_ctx(tmp_path, QUIRK_FFMPEG=str(tmp_path / "nope"))).status == MISSING


def test_disk_threshold(tmp_path, monkeypatch):
    class Usage:
        free = 10 * doctor.GB

    monkeypatch.setattr(doctor.shutil, "disk_usage", lambda p: Usage)
    assert doctor._disk_check("d", tmp_path, 5).status == OK
    c = doctor._disk_check("d", tmp_path / "not" / "yet", 30)
    assert c.status == MISSING and "not created yet" in c.detail


def test_store_and_cache_defaults(tmp_path):
    ctx = _ctx(tmp_path / "quirk_studio")
    assert doctor.default_store(ctx) == tmp_path / "quirk_studio_store"
    assert doctor.default_store(_ctx(tmp_path, QUIRK_STORE="X:/s")) == Path("X:/s")
    assert doctor.default_render_cache(_ctx(tmp_path, QUIRK_CACHE="/c")) == Path("/c")


def test_broken_check_does_not_hide_others(monkeypatch, tmp_path):
    def boom(ctx):
        raise RuntimeError("bad")

    monkeypatch.setattr(doctor, "CHECKS", [boom, doctor.check_python])
    res = doctor.run_checks(_ctx(tmp_path))
    assert [c.status for c in res][0] == UNKNOWN and res[1].name == "python"


def test_cli_doctor_json(capsys):
    assert cli.main(["doctor", "--json"]) == 0
    checks = json.loads(capsys.readouterr().out)
    names = {c["name"] for c in checks}
    assert {"python", "ffmpeg", "node", "browser", "fonts", "tts", "wsl2", "git-lfs", "disk-repo"} <= names
    assert all(c["status"] in STATUSES for c in checks)


def test_cli_strict_exit_code(monkeypatch, capsys):
    monkeypatch.setattr(doctor, "run_checks", lambda: [doctor.Check("x", MISSING, "gone")])
    assert cli.main(["doctor"]) == 0
    assert cli.main(["doctor", "--strict"]) == 1
    monkeypatch.setattr(doctor, "run_checks", lambda: [doctor.Check("x", MISSING, "gone", required=False)])
    assert cli.main(["doctor", "--strict"]) == 0


@pytest.mark.parametrize("system", ["Linux", "Windows"])
def test_wslconfig_never_required(tmp_path, system):
    assert doctor.check_wslconfig(_ctx(tmp_path, system=system, USERPROFILE=str(tmp_path))).required is False


def test_run_times_out_instead_of_hanging():
    import sys
    import time

    t0 = time.monotonic()
    rc, out = doctor._run([sys.executable, "-c", "import time; time.sleep(30)"], timeout=1)
    assert (rc, out) == (-1, b"") and time.monotonic() - t0 < 15


def test_run_captures_stdout():
    import sys

    assert doctor._run([sys.executable, "-c", "print('hi')"]) == (0, b"hi" + __import__("os").linesep.encode())


def test_run_missing_executable():
    assert doctor._run(["definitely-not-a-real-tool-xyz"]) == (-1, b"")
