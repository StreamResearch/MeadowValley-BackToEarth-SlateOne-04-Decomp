# Changelog

All notable changes to this repository are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project uses rolling date-stamped tracking (`YYYY-MM-DD` + Git commit SHA).

## [Unreleased]


### Changed
- **Workspace Hygiene (`/clean` -- 2026-12-13)**: created version snapshot HarvestMoonBackToNature-PlayStation-v0.2.2-2026-12-13.7z.

## [2026-12-21]

### Changed
- Switched project versioning policy from Semantic Versioning to rolling date-stamped tracking (`YYYY-MM-DD` + Git commit SHA).

## [2026-12-08]

### Added
- **Clean-Room `D5_ByteExact` MIPS R3000A+COP0+GTE Assembler (`14/14` Binaries):** Added `mips_r3000a_isa.py`, `mips_r3000a_d5.py`, `d5_asm_emitter.py`, and `build_and_verify_d5.py` to emit symbol-resolved assembly under gitignored `Corpus/tiers/D5_ByteExact/` (`0` raw hex comment leaks) and rebuild `SLUS_011.15` plus all 13 linked overlays (`202,601` instructions, `0` mismatched bytes, exact SHA-256 in `Dev/schemas/d5_byte_match.json`).
- **Headless `D4b` 600-Frame Lockstep & Deterministic Trace Recorder (`22/22`):** Added `d4_trace_log.h/.c`, `parity_overlay_and_trace_tests.c`, `d4_trace_fixtures.json` (4 scenes, 8 frames), `d4b_oracle_bridges.py`, and `run_d4b_lockstep.py` verifying 600/600 identical frames across 5 scenes in headless PCSX-Redux + OpenBIOS alongside live `reStation` interpreter validation (`80,384` words `byteMatch=True`).
- **`S5_ArchivalReference` Round-Trip & Unified `D5` Verifier:** Added `verify_s5_archival.py` (`6/6` bit-exact round-trips across `A_FILE.HDT/.BIN`, 13 overlays, Part 9 VAB/SEQ, 4 XA streams, 52 sprite packs, 12 TIMs, 251-block XOR diary saves, and manuals), `verify_track_d5.py`, `test_hmbtn_d5_s5.py` (`20/20` unit tests), and `Dev/docs/stages/06-stage5-d4b-d5-and-s5-archival.md`.

### Changed
- **Manifest, Recipe & Cross-Platform D4 Build Promotion:** Promoted `Dev/research.manifest.json`, `Dev/schemas/decomp_recipe.json`, and `active.state` to `0.2.2` (`currentDecompTier: "D5"`, `d4ParityTier: "D4b"`, `currentStudyTier: "S5"`), updated `materialize_decomp_tiers.py` for `D5_ByteExact`, and enabled Linux/Windows cross-platform Pass 2 parity builds in `build_and_verify_d4.py`.
- Updated `Dev/scripts/package_release.py` to resolve `Dev/docs/FEATURES.md` under the 4-file clean outer root standard (`20/20` unit tests passing).
- **Workspace Hygiene (`/clean` -- 2026-11-20)**: created version snapshot HarvestMoonBackToNature-PlayStation-v0.2.1-2026-11-20.7z.

## [2026-11-18]

### Added
- **Multi-Tier Snapshot Materializer:** Added `materialize_decomp_tiers.py` to preserve `D1_Raw`, `D2_Structured`, `D3_Mapped`, and `D4_CleanSource` snapshots side-by-side (`--offline-synthetic` supported).
- **Fixed-Point GTE & Sim Parity Suite:** Added `hm_gte_cop2.h` and `parity_sim_and_gte_tests.c` covering 12 deterministic `Q12` `COP2` and farm/save-XOR parity checks (`D4a` Subsystem Parity).
- **Empirical Findings Docs & Contributor Guide:** Added three findings spokes under `Dev/docs/findings/` covering dual-slot overlays, farm RNG/bitsets, and MIPS ABI normalization, plus `CONTRIBUTING.md`.
- **Automated Release Packager & 10-Invariant Gate:** Added `Dev/scripts/package_release.py` and `test_package_release.py` to build wrapped clean-room release mirrors and reject duplicate `.decomp` files, stale docs, flat ZIPs, `AGENTS.md` leaks, or hash drift.

### Changed
- **Clean-Room Package & Plain-English Docs Sync:** Renamed the clean-room `.decomp` package to `MeadowValley-BackToEarth-SlateOne-04.decomp` (`meadowvalley-backtoearth-slateone-04`), moved commercial trademark references strictly to `## License & Legal`, aligned `D4_CleanSource` / `D4a` terminology, and rewrote root documentation (`README.md`, `FEATURES.md`, `ROADMAP.md`, `CHANGELOG.md`, `SECURITY.md`) for plain-English readability.
- **52-Module Clean C Consolidation:** Merged 512 mechanical fragment files into 52 cohesive C modules (`0` decompiler-tell hits, typed arrays/enums/structs) compiled into `libharvest_moon_btn_d4.a`.
- **Zero-Warning Compiler Gate:** Removed `-Wno-everything` suppressions in favor of `-Wall -Wextra -Wno-unused-parameter` with zero errors or warnings across Zig and `clangd`.
- **Architecture & Package Sync:** Expanded `Dev/docs/ARCHITECTURE.md` to 10 sections and exported the updated 69-entry `.decomp` bundle.

### Fixed
- **Signedness, Halfword & Aliasing Fixes:** Resolved `-Wsign-compare` warnings in `psyq_libgs_fnt_kanji.c`, guarded `hm_cd_is_queue_busy` for host parity builds, and fixed halfword reads/writes in field/barn state helpers.

## [2026-11-17]

### Added
- **Clean-Room `.decomp` Exporter:** Added `export_decomp_bundle.py` targeting `reStation` (`0.2.x`) with `--verify-cleanroom` self-checks.
- **Modular Container Decoders:** Added pure-stdlib decoders for overlays, sound banks, sprites, and diary saves alongside isolated `unittest` coverage.
- **Format Specification Docs & Security Policy:** Added four specification docs under `Dev/docs/specifications/` and root `SECURITY.md`.

### Changed
- **Full SHA-256 Disc Gate:** Updated `hmbtn_unpack.py` to verify the full 133 MB `A_FILE.BIN` checksum before extraction and fail closed with `MISSING_CORPUS_MEDIA` JSON when media is absent.
- **Clean-Room Schema Scrub:** Cleared all retail string arrays from `call_graph.json`, replaced vendor SDK comments in headers with neutral MIPS ABI notes, and scrubbed local paths across tracked files.

### Fixed
- **Verifier & `.gitignore` Fixes:** Updated `verify_track_d4.py` to validate all 514 ELF32 MIPS object headers and updated `.gitignore` to exclude local data and `.decomp` scratch files.

## [2026-11-15]

### Changed
- Standardized the repository on the 3-folder clean-room layout (`Archive/`, `Corpus/`, `Dev/`).

### Fixed
- Decoupled stage verification scripts from legacy workspace paths.

## [2026-11-14]

### Added
- Initial standalone clean-room repository with `hmbtn_unpack.py`, `hmbtn_assets.py`, MIPS ELF32 build/parity harness, and technical manuals.
