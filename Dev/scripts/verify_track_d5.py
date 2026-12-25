# @module: HarvestMoonBTN.Dev.scripts.verify_track_d5
# @purpose: Unified Tier R Stage D0-D5 / S0-S5 integrity, schemas, SLOC, and clean-room verifier
# @depends-on: argparse, hashlib, json, pathlib, re, shutil, subprocess, sys, typing
# @exports: main

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib
import json
import re
import shutil
import subprocess
import sys
import types
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
DEV_DIR = SCRIPT_DIR.parent
REPO_ROOT = DEV_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from craftsmanship_d4_type_gates import find_strict_craftsmanship_artifacts  # noqa: E402
from mips_r3000a_d5 import run_isa_selftest  # noqa: E402
from verify_track_d4 import count_code_sloc  # noqa: E402

GAME_ID = "harvest-moon-btn"
BANNED_LEGACY_KEYS = frozenset({
    "passed", "errors", "warnings", "archiveFile", "archiveBytes",
    "parityTestsTotal", "frameDiffCount", "frameMismatchCount",
})
_RAW_HEX_CMT_RE = re.compile(r"/\*\s*[0-9a-fA-F]+\s+[0-9a-fA-F]{8}\s+[0-9a-fA-F]{8}\s*\*/")
_BANNED_EXTS = (".bin", ".cue", ".iso", ".exe", ".dll", ".o", ".a", ".s", ".asm", ".7z", ".zip", ".tim", ".vab", ".seq", ".xa")


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def _rec(checks: list[dict[str, Any]], name: str, ok: bool, detail: str) -> None:
    checks.append({"name": name, "isPassed": bool(ok), "detail": detail})


def _find_banned_or_non_camel(obj: Any, check_camel: bool = False) -> list[str]:
    bad: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in BANNED_LEGACY_KEYS or (check_camel and ("_" in k or (k and k[0].isupper()))):
                bad.append(k)
            bad.extend(_find_banned_or_non_camel(v, check_camel))
    elif isinstance(obj, list):
        for item in obj:
            bad.extend(_find_banned_or_non_camel(item, check_camel))
    return sorted(set(bad))


def _check_manifest(checks: list[dict[str, Any]]) -> dict[str, Any]:
    m = _load_json(DEV_DIR / "research.manifest.json")
    if not isinstance(m, dict):
        _rec(checks, "manifest_honest_state", False, "Missing Dev/research.manifest.json")
        return {}
    gates, t_cur, s_cur = m.get("gates") or {}, m.get("currentDecompTier"), m.get("currentStudyTier")
    d_req = ("D0", "D1", "D2", "D3", "D4", "D5") if t_cur == "D5" else ("D0", "D1", "D2", "D3", "D4")
    s_req = ("S0", "S1", "S2", "S3", "S4", "S5") if s_cur == "S5" else ("S0", "S1", "S2", "S3", "S4")
    base_pres = ["D1_Raw", "D2_Structured", "D3_Mapped", "D4_CleanSource"]
    exp_pres = [*base_pres, "D5_ByteExact"] if t_cur == "D5" else base_pres
    met = m.get("metrics") or {}
    ws_ok = (DEV_DIR / str(m.get("workspaceFile") or "")).is_file()
    ok = (
        m.get("schemaVersion") == 2 and m.get("gameId") == GAME_ID
        and t_cur in ("D4", "D5") and m.get("goalDecompTier") == "D5"
        and s_cur in ("S4", "S5") and m.get("goalStudyTier") == "S5"
        and (m.get("d4ParityTier") == "D4b" if t_cur == "D5" else m.get("d4ParityTier") in ("D4a", "D4b"))
        and m.get("preservedTiers") == exp_pres
        and all((gates.get(t) or {}).get("passed") is True for t in (*d_req, *s_req))
        and met.get("failedFunctions") == 0 and met.get("functionsTotal") == 3828
        and met.get("globalsTotal") == 3497 and met.get("globalsMapped") == 3497 and ws_ok
    )
    _rec(checks, "manifest_honest_state", ok, f"D={t_cur}/{m.get('goalDecompTier')}, S={s_cur}/{m.get('goalStudyTier')}, parity={m.get('d4ParityTier')}, ws={ws_ok}")
    return m


def _check_schemas_and_reports(man: dict[str, Any], checks: list[dict[str, Any]]) -> dict[str, tuple[int, str]]:
    sc = DEV_DIR / "schemas"
    integ = _load_json(sc / "standalone_integrity.json")
    vfiles = integ.get("verified_files") or {} if isinstance(integ, dict) else {}
    exp_map = {rel: (int(meta["bytes"]), str(meta["sha256"]).lower()) for rel, meta in vfiles.items() if isinstance(meta, dict)}
    _rec(checks, "standalone_integrity_v2", isinstance(integ, dict) and integ.get("schemaVersion") == 2 and len(exp_map) == 37, f"files={len(exp_map)}/37")

    d4, s4, d5 = _load_json(sc / "d4_build_report.json"), _load_json(sc / "s4_verify_report.json"), _load_json(sc / "d5_byte_match.json")
    lock, s5, cov = _load_json(sc / "d4b_lockstep_report.json"), _load_json(sc / "s5_gold_report.json"), _load_json(sc / "spec_coverage.json")
    flags_ok = {"-Wall", "-Wextra", "-Wno-unused-parameter"}.issubset(set(d4.get("compilerFlags") or [])) if isinstance(d4, dict) else False
    bad_d4 = _find_banned_or_non_camel({k: v for k, v in d4.items() if k not in {"compiledFiles", "compilerErrors", "compilerWarnings", "parityTestsPassed", "parityPassed"}}) if isinstance(d4, dict) else ["missing"]
    d4_ok = isinstance(d4, dict) and d4.get("schemaVersion") == 2 and d4.get("isPassed") is True and d4.get("compilerErrorCount") == 0 and d4.get("compilerWarningCount") == 0 and d4.get("craftsmanshipTellCount") == 0 and flags_ok and not _find_banned_or_non_camel(d5) and not bad_d4
    s4_ok = isinstance(s4, dict) and s4.get("isPassed") is True and s4.get("compilerErrorCount") == 0 and s4.get("compilerWarningCount") == 0
    d5_ok = (
        isinstance(d5, dict) and d5.get("isPassed") is True and d5.get("matchedBinaryCount") == 14
        and d5.get("mismatchedBytes") == 0 and d5.get("dataFallbackWords") == 0
        and bool((d5.get("buildProvenance") or {}).get("assembler")) and not _find_banned_or_non_camel(d5)
    )
    _rec(checks, "d4_s4_d5_reports_v2", d4_ok and s4_ok and d5_ok, f"d4={d4_ok}, s4={s4_ok}, d5={d5_ok}, flags={flags_ok}")

    is_d4b = man.get("d4ParityTier") == "D4b"
    bad_lock = _find_banned_or_non_camel(lock, check_camel=True) if isinstance(lock, dict) and lock else ["missing"]
    lock_ok = (not is_d4b and not lock) or (
        isinstance(lock, dict) and lock.get("isPassed") is True and lock.get("mismatchedFrames") == 0
        and lock.get("executionSubject") == "decompiled_source"
        and int(lock.get("totalFrames", 0)) >= 600 and bool(lock.get("oracleType")) and not bad_lock
    )
    _rec(checks, "d4b_lockstep_report_v2", lock_ok, f"isD4b={is_d4b}, badKeys={bad_lock}, frames={lock.get('matchedFrames') if isinstance(lock, dict) else None}")

    is_s5 = man.get("currentStudyTier") == "S5"
    s5_ok = (not is_s5 and not s5) or (isinstance(s5, dict) and s5.get("isPassed") is True and s5.get("mismatchedBytes") == 0 and s5.get("unresolvedFieldCount") == 0 and not _find_banned_or_non_camel(s5))
    cov_ok = isinstance(cov, dict) and cov.get("isPassed") is True and cov.get("unresolvedFieldCount") == 0 and len(list((DEV_DIR / "docs" / "specifications").glob("*.md"))) >= 4
    _rec(checks, "s5_and_specs_closure", s5_ok and cov_ok, f"s5={s5_ok}, specsUnres={cov.get('unresolvedFieldCount') if isinstance(cov, dict) else None}")
    return exp_map


_LEGACY_STAGE02 = frozenset({"hmbtn_unpack.py", "stage1_indexer.py", "stage2_anchors_builder.py"})


def _check_sloc_and_git(checks: list[dict[str, Any]]) -> None:
    over: list[str] = []
    for fp in sorted(SCRIPT_DIR.rglob("*.py")):
        if "tests" in fp.parts or "__pycache__" in fp.parts:
            continue
        lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
        sloc = count_code_sloc(fp)
        raw_cap = 350 if fp.name.startswith("craftsmanship_") else (325 if fp.name == "patch_ps1_reexport_and_compat.py" else 400)
        if len(lines) > raw_cap or (fp.name not in _LEGACY_STAGE02 and sloc > 250):
            over.append(f"{fp.name}(sloc={sloc},raw={len(lines)})")
    for fp in sorted((SCRIPT_DIR / "d4_harness").glob("*")):
        if fp.is_file() and fp.suffix.lower() in (".c", ".h"):
            lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
            sloc = count_code_sloc(fp)
            if sloc > 250 or len(lines) > 400:
                over.append(f"{fp.name}(sloc={sloc},raw={len(lines)})")
    _rec(checks, "sloc_and_harness_limits", not over, f"over={over}")

    leaks: list[str] = []
    for cmd in (["git", "-C", str(REPO_ROOT), "status", "--short"], ["git", "-C", str(REPO_ROOT), "ls-files"]):
        gp = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", timeout=15)
        for raw in gp.stdout.splitlines():
            p = (raw[3:].strip() if cmd[-1] == "--short" else raw.strip()).strip('"').replace("\\", "/")
            if "Corpus/" in p or p.lower().endswith(_BANNED_EXTS):
                leaks.append(p)
    _rec(checks, "git_cleanroom_hygiene", not leaks, f"leaks={sorted(set(leaks))[:5]}")


def _check_corpus_artifacts(corpus_dir: Path, exp_map: dict[str, tuple[int, str]], man: dict[str, Any], tools_dir: Path | None, checks: list[dict[str, Any]]) -> None:
    sa_dir, read_dir, work_dir = corpus_dir / "standalone", corpus_dir / "readable", corpus_dir / "work"
    bad_sa = [rel for rel, (sz, sha) in exp_map.items() if not (fp := sa_dir / rel).is_file() or fp.stat().st_size != sz or _sha256_file(fp) != sha]
    _rec(checks, "corpus_standalone_37", len(exp_map) == 37 and not bad_sa, f"entries={len(exp_map)}, bad={bad_sa[:3]}")

    c_files = sorted(read_dir.rglob("*.c"))
    tells = sum(len(find_strict_craftsmanship_artifacts(fp.read_text(encoding="utf-8", errors="replace"))) for fp in c_files)
    compat = read_dir / "include" / "ghidra_compat.h"
    rec_inc = compat.is_file() and bool(re.search(r'^\s*#include\s+"[^"]*_types\.h"', compat.read_text(encoding="utf-8"), re.M))
    clangd = shutil.which("clangd")
    clangd_ok = True
    if clangd and (read_dir / "compile_commands.json").is_file() and (read_dir / "src" / "core_mainloop" / "core_mainloop.c").is_file():
        cp = subprocess.run([clangd, "--tweaks=-SwapBinaryOperands", f"--compile-commands-dir={read_dir}", f"--check={read_dir / 'src' / 'core_mainloop' / 'core_mainloop.c'}"], capture_output=True, text=True, timeout=30)
        clangd_ok = cp.returncode == 0
    _rec(checks, "corpus_readable_52_and_clangd", len(c_files) == 52 and tells == 0 and compat.is_file() and not rec_inc and clangd_ok, f"c={len(c_files)}/52, tells={tells}, clangdOk={clangd_ok}")

    d5_dir, d5_build = corpus_dir / "tiers" / "D5_ByteExact", work_dir / "d5_build"
    asm_files = [d5_dir / "SLUS_011.15.asm", *sorted((d5_dir / "overlays").glob("*.asm"))]
    raw_leaks = [p.name for p in asm_files if not p.is_file() or _RAW_HEX_CMT_RE.search(p.read_text(encoding="utf-8", errors="replace"))]
    bin_rels = ["disc/files/SLUS_011.15", *[f"overlays/{p.stem}.EXE" for p in sorted((d5_dir / "overlays").glob("*.asm"))]]
    bad_d5 = [r for r in bin_rels if not (fp := d5_build / r).is_file() or _sha256_file(fp) != exp_map.get(r, (0, ""))[1]]
    _rec(checks, "d5_asm_and_14_binary_sha256", len(asm_files) == 14 and not raw_leaks and len(bin_rels) == 14 and not bad_d5, f"asm={len(asm_files)}/14, rawLeaks={raw_leaks[:3]}, badBin={bad_d5[:3]}")

    rd_tools = tools_dir if (tools_dir and (tools_dir / "decomp" / "tier_verifier.py").is_file()) else next((p / "Personal/R&D/Dev/tools" for p in REPO_ROOT.parents if (p / "Personal/R&D/Dev/tools/decomp/tier_verifier.py").is_file()), None)
    if rd_tools is not None:
        if str(rd_tools) not in sys.path:
            sys.path.insert(0, str(rd_tools))
        try:
            verify_track = importlib.import_module("decomp.tier_verifier").verify_track
        except ModuleNotFoundError:
            pkg = types.ModuleType("decomp")
            pkg.__path__ = [str(rd_tools / "decomp")]
            sys.modules["decomp"] = pkg
            verify_track = importlib.import_module("decomp.tier_verifier").verify_track
        errs = list(verify_track(REPO_ROOT, target_tier="D5", run_clangd_check=False).get("errors") or [])
        if man.get("currentStudyTier") == "S5":
            errs.extend(verify_track(REPO_ROOT, target_tier="S5", run_clangd_check=False).get("errors") or [])
        _rec(checks, "rd_optional_tier_verifier", not errs, f"errors={errs}")
    else:
        _rec(checks, "rd_optional_tier_verifier", True, "optional R&D tools absent; skipped")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Verify Tier R Harvest Moon BTN D0-D5 / S0-S5 integrity, SLOC, and hygiene.")
    ap.add_argument("--data-dir", type=Path, default=None)
    ap.add_argument("--log-dir", type=Path, default=None)
    ap.add_argument("--tools-dir", type=Path, default=None)
    ap.add_argument("--offline-synthetic", action="store_true")
    args = ap.parse_args(argv)

    corpus_dir = args.data_dir.resolve() if args.data_dir is not None else (REPO_ROOT / "Corpus")
    if not args.offline_synthetic and (not (corpus_dir / "standalone" / "disc" / "files").is_dir() or not (corpus_dir / "readable").is_dir()):
        payload = {"schemaVersion": 2, "status": "MISSING_CORPUS_MEDIA", "isPassed": False, "dataDir": str(corpus_dir), "message": "Corpus media missing; pass --data-dir or --offline-synthetic."}
        print(json.dumps(payload, indent=2))
        return 2

    checks: list[dict[str, Any]] = []
    try:
        run_isa_selftest()
        _rec(checks, "d5_mips_r3000a_selftest", True, "24/24 instructions + labels exact")
    except Exception as exc:
        _rec(checks, "d5_mips_r3000a_selftest", False, str(exc))
    man = _check_manifest(checks)
    exp_map = _check_schemas_and_reports(man, checks)
    _check_sloc_and_git(checks)
    if not args.offline_synthetic:
        _check_corpus_artifacts(corpus_dir, exp_map, man, args.tools_dir, checks)

    passed_n = sum(1 for c in checks if c["isPassed"])
    summary = {"schemaVersion": 2, "gameId": GAME_ID, "mode": "offline-synthetic" if args.offline_synthetic else "full", "isPassed": passed_n == len(checks), "checksPassedCount": passed_n, "checksTotalCount": len(checks), "checks": checks, "generatedAtUtc": _utc_now()}
    if args.log_dir is not None:
        args.log_dir.mkdir(parents=True, exist_ok=True)
        (args.log_dir / "verify_track_d5.log").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if summary["isPassed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
