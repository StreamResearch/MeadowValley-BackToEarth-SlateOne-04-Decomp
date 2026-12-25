# @module: HarvestMoonBTN.Dev.scripts.tests.test_hmbtn_d5_s5
# @purpose: Unit tests for D5 MIPS R3000A+GTE assembler, D4b lockstep, S5 archival verifier, SLOC, and clean-room invariants
# @depends-on: json, re, subprocess, sys, tempfile, unittest, pathlib
# @exports: TestHmbtnD5S5

from __future__ import annotations

import json
import re
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = TESTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))
if str(TESTS_DIR) not in sys.path:
    sys.path.insert(0, str(TESTS_DIR))

from mips_r3000a_d5 import assemble_text, run_isa_selftest  # noqa: E402
from test_hmbtn_decomp_cleanroom import validate_cleanroom_tree  # noqa: E402
from verify_track_d4 import count_code_sloc  # noqa: E402

_NEW_SCRIPTS = (
    "mips_r3000a_isa.py",
    "mips_r3000a_d5.py",
    "d5_asm_emitter.py",
    "build_and_verify_d5.py",
    "d4b_oracle_bridges.py",
    "run_d4b_lockstep.py",
    "verify_s5_archival.py",
    "verify_track_d5.py",
)


def _has_underscore_key(obj: object) -> bool:
    if isinstance(obj, dict):
        return any("_" in k or (k and k[0].isupper()) or _has_underscore_key(v) for k, v in obj.items())
    if isinstance(obj, list):
        return any(_has_underscore_key(item) for item in obj)
    return False


class TestHmbtnD5S5(unittest.TestCase):
    """Verify D5 assembler, D4b lockstep, S5 archival verifier, SLOC caps, and clean-room guards."""

    def test_mips_r3000a_isa_and_pseudo_ops(self) -> None:
        run_isa_selftest()
        asm = """
        CAR_SYM = 0x80088000
        .org 0x80010000
        start:
            nop
            lui $v0, 0x1234
            ori $v0, $v0, 0x5678
            addu $a0, $v0, $zero
            lui $t0, %hi(CAR_SYM)
            lw $t1, %lo(CAR_SYM)($t0)
            bnez $a0, target
            sll $t2, $t1, 3
            mult $t1, $t2
            mflo $t3
            mfc0 $t4, Status
            mtc2 $t4, $6
            rtps
            cfc2 $t5, $31
            j target
            jr $ra
        target:
            .word 0xAABBCCDD
            .ascii "HM!"
            .byte 0
        """
        raw, orig, syms = assemble_text(asm)
        self.assertEqual(orig, 0x80010000)
        self.assertEqual(syms["target"], 0x80010000 + 16 * 4)
        words = list(struct.unpack_from("<17I", raw, 0))
        self.assertEqual(words[0], 0x00000000)
        self.assertEqual(words[4], 0x3C088009)  # %hi(0x80088000) carries +1 to 0x8009
        self.assertEqual(words[5], 0x8D098000)  # %lo(0x80088000) == -0x8000
        self.assertEqual(words[10], 0x400C6000)  # mfc0 $t4, Status
        self.assertEqual(words[11], 0x488C3000)  # mtc2 $t4, $6
        self.assertEqual(words[12], 0x4A180001)  # rtps
        self.assertEqual(words[13], 0x484DF800)  # cfc2 $t5, $31
        self.assertEqual(words[16], 0xAABBCCDD)
        self.assertEqual(raw[-4:], b"HM!\x00")

    def test_build_and_verify_d5_synthetic_and_fail_closed(self) -> None:
        script = str(SCRIPTS_DIR / "build_and_verify_d5.py")
        ok = subprocess.run([sys.executable, "-B", script, "--offline-synthetic", "--no-write-report"], capture_output=True, text=True, timeout=30)
        self.assertEqual(ok.returncode, 0, ok.stderr or ok.stdout)
        rep = json.loads(ok.stdout)
        self.assertIs(rep["isPassed"], True)
        self.assertEqual(rep["mismatchedBytes"], 0)

        with tempfile.TemporaryDirectory() as tmp:
            fail = subprocess.run([sys.executable, "-B", script, "--data-dir", tmp, "--no-write-report"], capture_output=True, text=True, timeout=30)
            self.assertEqual(fail.returncode, 2)
            self.assertEqual(json.loads(fail.stdout)["status"], "MISSING_CORPUS_MEDIA")

    def test_run_d4b_lockstep_synthetic_and_fail_closed(self) -> None:
        script = str(SCRIPTS_DIR / "run_d4b_lockstep.py")
        with tempfile.TemporaryDirectory() as tmp:
            ok = subprocess.run([sys.executable, "-B", script, "--offline-synthetic", "--out-dir", tmp], capture_output=True, text=True, timeout=30)
            self.assertEqual(ok.returncode, 0, ok.stderr or ok.stdout)
            rep = json.loads(ok.stdout)
            self.assertIs(rep["isPassed"], True)
            self.assertEqual(rep["mismatchedFrames"], 0)
            self.assertFalse(_has_underscore_key(rep))

            fail = subprocess.run([sys.executable, "-B", script, "--data-dir", tmp, "--out-dir", tmp], capture_output=True, text=True, timeout=30)
            self.assertEqual(fail.returncode, 2)
            self.assertEqual(json.loads(fail.stdout)["status"], "MISSING_CORPUS_MEDIA")

    def test_verify_s5_archival_synthetic_and_fail_closed(self) -> None:
        script = str(SCRIPTS_DIR / "verify_s5_archival.py")
        ok = subprocess.run([sys.executable, "-B", script, "--offline-synthetic", "--no-write-report"], capture_output=True, text=True, timeout=30)
        self.assertEqual(ok.returncode, 0, ok.stderr or ok.stdout)
        rep = json.loads(ok.stdout)
        self.assertIs(rep["isPassed"], True)
        self.assertEqual(rep["mismatchedBytes"], 0)
        self.assertEqual(rep["unresolvedFieldCount"], 0)

        with tempfile.TemporaryDirectory() as tmp:
            fail = subprocess.run([sys.executable, "-B", script, "--data-dir", tmp], capture_output=True, text=True, timeout=30)
            self.assertEqual(fail.returncode, 2)
            self.assertEqual(json.loads(fail.stdout)["status"], "MISSING_CORPUS_MEDIA")

    def test_verify_track_d5_synthetic_and_sloc_cleanroom(self) -> None:
        script = str(SCRIPTS_DIR / "verify_track_d5.py")
        ok = subprocess.run([sys.executable, "-B", script, "--offline-synthetic"], capture_output=True, text=True, timeout=30)
        self.assertEqual(ok.returncode, 0, ok.stderr or ok.stdout)
        rep = json.loads(ok.stdout)
        self.assertIs(rep["isPassed"], True)

        win_re = re.compile(r"[A-Za-z]:\\(?:Users|Projects|Programs)", re.IGNORECASE)
        targets = [*(SCRIPTS_DIR / name for name in _NEW_SCRIPTS), TESTS_DIR / "test_hmbtn_d5_s5.py", *(SCRIPTS_DIR / "d4_harness").glob("*.[ch]")]
        for fp in targets:
            txt = fp.read_text(encoding="utf-8")
            self.assertLessEqual(len(txt.splitlines()), 400, f"{fp.name} > 400 lines")
            self.assertLessEqual(count_code_sloc(fp), 250, f"{fp.name} > 250 SLOC")
            self.assertNotIn("file" + "://", txt.lower(), f"file URI in {fp.name}")
            self.assertIsNone(win_re.search(txt), f"win path in {fp.name}")
            self.assertNotIn("Psy" + "Q", txt, f"vendor token in {fp.name}")
        self.assertEqual(validate_cleanroom_tree(SCRIPTS_DIR), [])


if __name__ == "__main__":
    unittest.main()
