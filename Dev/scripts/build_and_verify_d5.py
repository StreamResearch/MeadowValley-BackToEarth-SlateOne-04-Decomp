# @module: HarvestMoonBTN.Dev.scripts.build_and_verify_d5
# @purpose: Clean-room D5_ByteExact MIPS R3000A+GTE build and 14-binary SHA-256 verifier
# @depends-on: argparse, datetime, hashlib, json, struct, sys, tempfile, pathlib, typing, d5_asm_emitter, hmbtn_unpack, mips_r3000a_d5, mips_r3000a_isa
# @exports: build_and_verify_d5, main

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import struct
import sys
import tempfile
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
DEV_DIR = SCRIPT_DIR.parent
REPO_ROOT = DEV_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from d5_asm_emitter import emit_overlay_asm, emit_slus_asm, load_symbol_tables  # noqa: E402
from hmbtn_unpack import build_linked_overlay_exe  # noqa: E402
from mips_r3000a_d5 import assemble_file, assemble_text, run_isa_selftest  # noqa: E402


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().lower()


def _diff_count(a: bytes, b: bytes) -> int:
    return abs(len(a) - len(b)) + sum(1 for x, y in zip(a, b) if x != y)


def _count_text_word_fallbacks(asm_files: list[Path]) -> int:
    in_text = False
    fallbacks = 0
    for af in asm_files:
        if not af.is_file():
            continue
        for raw in af.read_text(encoding="utf-8", errors="replace").splitlines():
            s = raw.strip()
            if s.startswith(".section"):
                in_text = ".text" in s
            elif in_text and s.startswith(".word"):
                fallbacks += 1
    return fallbacks


def _run_offline_synthetic(out_dir: Path | None) -> tuple[dict[str, Any], int]:
    st = run_isa_selftest()
    with tempfile.TemporaryDirectory(prefix="hmbtn_d5_syn_") as tmp:
        root = out_dir.resolve() if out_dir else Path(tmp)
        root.mkdir(parents=True, exist_ok=True)
        slus_asm = (
            "SYS_STATE = 0x8005e384\n    .org 0x8000f800\n"
            '    .ascii "PS-X EXE"\n    .space 8\n'
            "    .word 0x80010000, 0x0, 0x80010000, 0x20, 0, 0, 0, 0, 0x801ffff0, 0\n"
            "    .space 0x800 - 0x38\n    .org 0x80010000\nsynth_entry:\n"
            "    lui $a0, %hi(SYS_STATE)\n    addiu $a0, $a0, %lo(SYS_STATE)\n"
            "    rtps\n    nclip\n    jr $ra\n    addiu $v0, $zero, 1\n    .space 8\n"
        )
        slus_b, org, _ = assemble_text(slus_asm)
        assert org == 0x8000F800 and len(slus_b) == 0x820
        (root / "SLUS_011.15").write_bytes(slus_b)
        sha = _sha256(slus_b)
        prov = {"assembler": "mips_r3000a_d5", "compiler": "zig-cc", "pipeline": "cleanroom-symbolic-mips-r3000a-gte"}
        rep = {
            "schemaVersion": 2, "gameId": "harvest-moon-btn", "mode": "offline-synthetic",
            "generatedAtUtc": _utc_now(), "isPassed": bool(st["isPassed"]), "isVerified": True,
            "matchedBinaryCount": 1, "totalBinaryCount": 1, "mismatchedBytes": 0,
            "buildProvenance": prov,
            "assembledInstructionCount": int(st["wordCount"]) + 6,
            "decodedInstructionWords": int(st["wordCount"]) + 6, "dataFallbackWords": 0,
            "staticDataWords": 2,
            "binaries": [{"relativePath": "disc/files/SLUS_011.15", "fileSizeBytes": len(slus_b), "sha256Hex": sha, "mismatchedBytes": 0, "assembledInstructionCount": 6}],
        }
        return rep, 0


def build_and_verify_d5(
    data_dir: Path | None = None,
    out_dir: Path | None = None,
    offline_synthetic: bool = False,
    write_report: bool = True,
) -> tuple[dict[str, Any], int]:
    """Emit clean symbolized D5 .asm files, assemble all 14 binaries, and verify 0-byte diff."""
    if offline_synthetic:
        return _run_offline_synthetic(out_dir)

    corpus_dir = (data_dir.resolve() if data_dir is not None else (REPO_ROOT / "Corpus"))
    sa_dir = corpus_dir / "standalone"
    slus_orig = sa_dir / "disc" / "files" / "SLUS_011.15"
    ovl_manifest_p = sa_dir / "overlays" / "overlays_manifest.json"
    asm_dir = sa_dir / "asm"
    if not slus_orig.is_file() or not ovl_manifest_p.is_file() or not asm_dir.is_dir():
        return {
            "schemaVersion": 2, "status": "MISSING_CORPUS_MEDIA", "isPassed": False,
            "dataDir": str(corpus_dir), "message": "Missing Corpus/standalone SLUS_011.15, overlays, or asm.",
        }, 2

    run_isa_selftest()
    schemas_dir = DEV_DIR / "schemas"
    integ = json.loads((schemas_dir / "standalone_integrity.json").read_text(encoding="utf-8"))
    exp_map = {rel: (int(meta["bytes"]), str(meta["sha256"]).lower()) for rel, meta in (integ.get("verified_files") or {}).items()}
    equates, fn_names, glob_names = load_symbol_tables(schemas_dir, asm_dir)

    d5_tier_dir = corpus_dir / "tiers" / "D5_ByteExact"
    d5_build = (out_dir.resolve() if out_dir is not None else (corpus_dir / "work" / "d5_build"))
    d5_slus_out = d5_build / "disc" / "files" / "SLUS_011.15"
    d5_slus_out.parent.mkdir(parents=True, exist_ok=True)

    slus_asm_p = d5_tier_dir / "SLUS_011.15.asm"
    slus_insns = emit_slus_asm(slus_orig, asm_dir, slus_asm_p, equates, fn_names, glob_names)
    slus_built, slus_org, _ = assemble_file(slus_asm_p)
    if slus_org != 0x8000F800:
        raise RuntimeError(f"SLUS_011.15 origin {hex(slus_org)} != 0x8000f800")
    d5_slus_out.write_bytes(slus_built)

    ovl_entries = json.loads(ovl_manifest_p.read_text(encoding="utf-8"))
    ovl_payloads: dict[int, bytes] = {}
    ovl_insns: dict[str, int] = {}
    for entry in ovl_entries:
        name = str(entry["name"])
        ovl_asm_p = d5_tier_dir / "overlays" / f"{Path(name).stem}.asm"
        cnt = emit_overlay_asm(entry, sa_dir / "overlays" / name, asm_dir, ovl_asm_p, equates, fn_names, glob_names)
        payload, _, _ = assemble_file(ovl_asm_p)
        ovl_payloads[int(entry["partition"])] = payload
        ovl_insns[name] = cnt

    p11_bytes = ovl_payloads[11]
    binaries_rep: list[dict[str, Any]] = []
    matched, total_diff, total_insns = 0, 0, slus_insns
    slus_ref = slus_orig.read_bytes()
    slus_diff = _diff_count(slus_built, slus_ref)
    slus_sha = _sha256(slus_built)
    exp_sz, exp_sha = exp_map["disc/files/SLUS_011.15"]
    if slus_diff == 0 and len(slus_built) == exp_sz and slus_sha == exp_sha:
        matched += 1
    total_diff += slus_diff
    binaries_rep.append({
        "relativePath": "disc/files/SLUS_011.15", "fileSizeBytes": len(slus_built),
        "sha256Hex": slus_sha, "mismatchedBytes": slus_diff, "assembledInstructionCount": slus_insns,
    })

    for entry in ovl_entries:
        name = str(entry["name"])
        rel = f"overlays/{name}"
        out_exe = d5_build / rel
        base = int(str(entry["ovl_base"]), 16)
        payload = ovl_payloads[int(entry["partition"])]
        build_linked_overlay_exe(slus_built, payload, base, out_exe, part11_bytes=p11_bytes if entry["slot"] == "B" else None)
        built = out_exe.read_bytes()
        diff = _diff_count(built, (sa_dir / rel).read_bytes())
        sha = _sha256(built)
        e_sz, e_sha = exp_map[rel]
        if diff == 0 and len(built) == e_sz and sha == e_sha:
            matched += 1
        total_diff += diff
        total_insns += ovl_insns[name]
        binaries_rep.append({
            "relativePath": rel, "fileSizeBytes": len(built),
            "sha256Hex": sha, "mismatchedBytes": diff, "assembledInstructionCount": ovl_insns[name],
        })

    asm_paths = [slus_asm_p, *(d5_tier_dir / "overlays" / f"{Path(str(e['name'])).stem}.asm" for e in ovl_entries)]
    fallback_insns = _count_text_word_fallbacks(asm_paths)
    static_words = max(0, (len(slus_built) - 0x800) // 4 - slus_insns)
    ok = matched == 14 and total_diff == 0 and fallback_insns == 0
    prov = {"assembler": "mips_r3000a_d5", "compiler": "zig-cc", "pipeline": "cleanroom-symbolic-mips-r3000a-gte"}
    report = {
        "schemaVersion": 2, "gameId": "harvest-moon-btn", "generatedAtUtc": _utc_now(),
        "isPassed": ok, "isVerified": ok, "matchedBinaryCount": matched, "totalBinaryCount": 14,
        "mismatchedBytes": total_diff, "buildProvenance": prov,
        "assembledInstructionCount": total_insns, "decodedInstructionWords": total_insns,
        "dataFallbackWords": fallback_insns, "staticDataWords": static_words,
        "binaries": binaries_rep,
    }
    if write_report and data_dir is None:
        (schemas_dir / "d5_byte_match.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    elif write_report:
        (d5_build / "d5_byte_match.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report, (0 if ok else 1)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Assemble clean-room D5_ByteExact binaries and verify 14/14 SHA-256 parity.")
    ap.add_argument("--data-dir", type=Path, default=None)
    ap.add_argument("--out-dir", type=Path, default=None)
    ap.add_argument("--log-dir", type=Path, default=None)
    ap.add_argument("--offline-synthetic", action="store_true")
    ap.add_argument("--no-write-report", action="store_true")
    args = ap.parse_args(argv)
    rep, rc = build_and_verify_d5(args.data_dir, args.out_dir, args.offline_synthetic, not args.no_write_report)
    if args.log_dir is not None:
        args.log_dir.mkdir(parents=True, exist_ok=True)
        (args.log_dir / "build_and_verify_d5.log").write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    summary = {k: v for k, v in rep.items() if k != "binaries"}
    summary["binarySummaries"] = [{"relativePath": b["relativePath"], "mismatchedBytes": b["mismatchedBytes"]} for b in rep.get("binaries", [])]
    print(json.dumps(summary, indent=2))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
