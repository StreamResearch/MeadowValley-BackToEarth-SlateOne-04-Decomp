# @module: HarvestMoonBTN.Dev.scripts.tests.test_package_release
# @purpose: Isolated unit tests for Tier R release packaging and 10-invariant stage verification
# @depends-on: hashlib, json, re, shutil, sys, tempfile, unittest, zipfile, pathlib
# @exports: TestPackageRelease

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unittest
import zipfile

TESTS_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = TESTS_DIR.parent
for p in (SCRIPTS_DIR, TESTS_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import package_release as pr  # noqa: E402
import test_hmbtn_decomp_cleanroom as clean_test  # noqa: E402


def _make_synthetic_repo(root: Path) -> None:
    for rel in ("Dev/schemas", "Dev/scripts", "Dev/docs/plans", "Dev/docs/reports", "Dev/logs", "Corpus"):
        (root / rel).mkdir(parents=True, exist_ok=True)
    recipe = {
        "moduleId": "meadowvalley-backtoearth-slateone-04",
        "title": "MeadowValley BackToEarth (SlateOne) 04",
        "packageFileName": "MeadowValley-BackToEarth-SlateOne-04.decomp",
        "platformId": "ps1", "engineId": "reStation", "engineVersion": "0.2.0",
        "compatibleEngineTrack": "0.2.x", "decompSchemaVersion": "1.0.0",
        "targetDecompTier": "D4", "goalDecompTier": "D4", "packageVersion": "0.2.1",
        "upstreamResearchPath": "MeadowValley-BackToEarth-SlateOne-04-Decomp",
        "preloadRomDir": "data/rom", "recipeEntryPoint": "Dev/scripts/hmbtn_unpack.py",
        "customUnpackerScript": "Dev/scripts/hmbtn_unpack.py",
        "toolchainRequirements": {"minimumGhidraVersion": "11.2", "requiresHeadlessJdk": True},
    }
    (root / "Dev/schemas/decomp_recipe.json").write_text(json.dumps(recipe, indent=2), encoding="utf-8")
    (root / "Dev/scripts/hmbtn_unpack.py").write_text("# unpacker stub\n", encoding="utf-8")
    (root / "active.state").write_text(json.dumps({"schemaVersion": 2, "lifecycleState": "active", "version": "0.2.1"}), encoding="utf-8")
    (root / "Dev/research.manifest.json").write_text(json.dumps({"schemaVersion": 2, "gameId": "meadowvalley-btn", "version": "0.2.1"}), encoding="utf-8")
    for name in ("README.md", "FEATURES.md", "CHANGELOG.md", "ROADMAP.md", "SECURITY.md", "CONTRIBUTING.md", "LICENSE"):
        (root / name).write_text(f"# {name}\nSample content.\n", encoding="utf-8")
    (root / "AGENTS.md").write_text("# Agents anchor (must not enter release zip)\n", encoding="utf-8")
    (root / "Dev/docs/ARCHITECTURE.md").write_text("# Architecture\n", encoding="utf-8")
    (root / "Dev/docs/plans/0.2.1.md").write_text("# Local plan\n", encoding="utf-8")
    (root / "Dev/docs/reports/local.md").write_text("# Local report\n", encoding="utf-8")
    (root / "Dev/logs/run.log").write_text("local log\n", encoding="utf-8")
    (root / "Corpus/secret.c").write_text("// ignored\n", encoding="utf-8")


def _rewrite_zip(zip_path: Path, transform) -> None:
    with zipfile.ZipFile(zip_path, "r") as zin:
        items = [(i.filename, zin.read(i.filename)) for i in zin.infolist() if not i.is_dir()]
    new_items = transform(items)
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name, data in new_items:
            zout.writestr(name, data)


class TestPackageRelease(unittest.TestCase):
    """Verify SLOC/clean-room hygiene, release staging, and 10-invariant defect rejection."""

    def test_packager_sloc_and_cleanroom_hygiene(self) -> None:
        win_re = re.compile(r"[A-Za-z]:\\(?:Users|Projects|Programs)", re.IGNORECASE)
        for py in (SCRIPTS_DIR / "package_release.py", TESTS_DIR / "test_package_release.py"):
            lines = py.read_text(encoding="utf-8").splitlines()
            code_sloc = sum(1 for ln in lines if ln.strip() and not ln.strip().startswith("#"))
            self.assertLessEqual(len(lines), 320, f"{py.name} raw lines {len(lines)} > 320")
            self.assertLessEqual(code_sloc, 250, f"{py.name} code SLOC {code_sloc} > 250")
            txt = py.read_text(encoding="utf-8")
            self.assertNotIn("file" + "://", txt.lower(), f"file URI in {py.name}")
            self.assertIsNone(win_re.search(txt), f"workstation path in {py.name}")
            self.assertEqual(clean_test.validate_cleanroom_tree(py.parent) if py.parent == TESTS_DIR else [], [])
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copy2(SCRIPTS_DIR / "package_release.py", Path(tmp) / "package_release.py")
            self.assertEqual(clean_test.validate_cleanroom_tree(Path(tmp)), [])

    def test_package_release_passes_on_clean_synthetic_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root, out, logs = Path(tmp) / "repo", Path(tmp) / "stage", Path(tmp) / "logs"
            _make_synthetic_repo(root)
            has_7z = pr._find_7z() is not None
            rep = pr.package_release(out, repo_root=root, log_dir=logs, make_7z=has_7z)
            self.assertTrue(rep["isPassed"])
            self.assertEqual(rep["violations"], [])
            latest = out / "Latest"
            self.assertEqual(len(list(latest.iterdir())), 7)
            with zipfile.ZipFile(latest / rep["zipName"], "r") as zf:
                names = zf.namelist()
                self.assertTrue(all(n.startswith("MeadowValley-BackToEarth-SlateOne-04-Decomp-v0.2.1/") for n in names))
                self.assertFalse(any(n.endswith("AGENTS.md") or "/plans/" in n or "/reports/" in n or "/logs/" in n or "Corpus/" in n for n in names))
                self.assertEqual(sum(1 for n in names if n.endswith(".decomp")), 1)
            if has_7z:
                self.assertEqual((out / "Latest.7z").read_bytes(), (out / "v0.2.1.7z").read_bytes())
                self.assertTrue((out / "MeadowValley-BackToEarth-SlateOne-04-Decomp-v0.2.1-src.7z").is_file())
            self.assertTrue((logs / "package_release.log").is_file())

    def test_auditor_rejects_all_packaging_defects(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base_repo, base_out = Path(tmp) / "base_repo", Path(tmp) / "base_out"
            _make_synthetic_repo(base_repo)
            rep = pr.package_release(base_out, repo_root=base_repo, make_7z=False)
            wrap = "MeadowValley-BackToEarth-SlateOne-04-Decomp-v0.2.1/"

            def run_case(label: str, mutator) -> None:
                with self.subTest(defect=label):
                    c_repo, c_out = Path(tmp) / f"r_{label}", Path(tmp) / f"o_{label}"
                    shutil.copytree(base_repo, c_repo)
                    shutil.copytree(base_out, c_out)
                    mutator(c_repo, c_out, c_out / "Latest", c_out / "Latest" / rep["zipName"])
                    self.assertTrue(pr.audit_release_stage(c_out, c_repo, check_7z=False), f"Expected failure for {label}")

            run_case("dup_decomp", lambda r, o, l, z: _rewrite_zip(z, lambda items: items + [(f"{wrap}old-v0.2.1.decomp", (l / rep["packageFileName"]).read_bytes())]))
            run_case("dup_bytes", lambda r, o, l, z: _rewrite_zip(z, lambda items: items + [(f"{wrap}COPY_README.md", (r / "README.md").read_bytes())]))
            run_case("flat_zip", lambda r, o, l, z: _rewrite_zip(z, lambda items: [(n.split("/", 1)[1], d) for n, d in items]))
            run_case("leaked_agents", lambda r, o, l, z: _rewrite_zip(z, lambda items: items + [(f"{wrap}AGENTS.md", b"# leak\n")]))
            run_case("stale_readme", lambda r, o, l, z: (l / "README.md").write_text("# Stale\n", encoding="utf-8"))
            run_case("missing_decomp", lambda r, o, l, z: (l / rep["packageFileName"]).unlink())
            run_case("uncoded_zip", lambda r, o, l, z: z.rename(l / "HarvestMoonBackToNature-PlayStation-v0.2.1.zip"))
            run_case("bad_sha", lambda r, o, l, z: (l / "SHA256SUMS.txt").write_text(
                (l / "SHA256SUMS.txt").read_text(encoding="utf-8").replace(hashlib.sha256((l / "README.md").read_bytes()).hexdigest(), "0" * 64), encoding="utf-8"))
            run_case("ver_mismatch", lambda r, o, l, z: (r / "active.state").write_text(json.dumps({"schemaVersion": 2, "version": "0.2.0"}), encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
