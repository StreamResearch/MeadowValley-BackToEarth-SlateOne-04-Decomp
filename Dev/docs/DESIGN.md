# Research & Investigation Design: HarvestMoonBackToNature-PlayStation

- **Design Profile:** `RESEARCH_LAB` (`LAB`)
- **Versioning:** `Rolling / Date-Stamped` · **Last Updated:** `2026-12-08`
- **Active Focus:** `D3 / S4` (`D2 / S3 / R0 Honest Baseline; Downstream R3 Pending`)
- **Charter & Roadmap Anchors:** [CHARTER.md](CHARTER.md) · [ROADMAP.md](ROADMAP.md) · [ARCHITECTURE.md](ARCHITECTURE.md)

---

## 1. Product Vision & Core Capabilities

Clean-room MIPS32 decompilation research, binary format specifications, and portable `.decomp` package for `SLUS-01115`.

### Shipped & Scoped Capability Pillars
- [x] **Clean C Rewrite & Subsystem Parity** — All 3,828 indexed functions (52 logical modules) compile cleanly with zero warnings alongside 22 deterministic fixed-point GTE, simulation, and multi-scene trace checks.
- [x] **Execution Parity Lockstep Traces (`D4b`)** — 600-frame multi-scene RAM lockstep verified in headless PCSX-Redux + OpenBIOS alongside live `reStation` interpreter validation.
- [x] **1:1 Byte-Exact Matching (`D5`) & `S5` Archival** — Clean-room MIPS R3000A+COP0+GTE COP2 assembly rebuilds all `14 / 14` binaries (`0` mismatched bytes) alongside `6 / 6` bit-exact container round-trips.
- **Clean C Rewrite:** 3,828 indexed functions (2,575 game functions and 1,253 runtime SDK symbols) organized into 52 cohesive C modules that compile cleanly with zero warnings.
- **Container & Save Decoders:** Python tools for unpacking `A_FILE.BIN` overlays, audio banks, sprite sheets, and XOR-obfuscated memory card saves.
- **Typed ABI Headers:** Clean-room C structs, enums, and lookup tables covering game state, farm grids, fixed-point GTE math, and dialog glyphs.

---

## 2. Clean-Room Methodology, Corpus Isolation & Parity Bar

- **Gitignored Local Corpus (`Corpus/`):** Immutable `Corpus/standalone/` retail extracts (`IsReadOnly = true`, anchored by SHA-256 in [Dev/schemas/](../schemas/)) and generated `Corpus/readable/` worktrees stay 100% local and untracked.
- **Tracked Clean-Room Engineering (`Dev/`):** Only clean-room header schemas, symbol/global maps, deterministic verification scripts, and empirical hardware/subsystem specifications are committed.
- **Parity Progression:** Advances methodically across structured decompilation (`D0–D5`) and hardware/system study (`S0–S5`) gates without overclaiming byte-exact or execution parity ahead of verified traces.

---

## 3. Data, Configuration & Failure-Mode Contracts

- **Configuration Precedence:** Explicit CLI flags (`--data-dir`, `--config`, `--log-dir`, `--port`) override environment variables, which override local workspace defaults—ensuring automated tests never touch live production state.
- **Graceful Degradation:** Missing optional inputs, offline endpoints, or corrupted local cache files surface clear recovery guidance rather than silent data loss or unhandled crashes.

---

## 4. Design Change Log

- **`2026-11-30` (`v0.2.1` -> `v0.2.1`):** Synthesized baseline living design specification from shipped architecture, feature registry, and roadmap horizons.
- **`2026-12-08` (`v0.2.1` -> `v0.2.2`):** Verified `D4b` 600-frame PCSX-Redux + OpenBIOS lockstep (`reStation` witness), `D5_ByteExact` 14/14 clean-room MIPS R3000A+GTE binary match, and `S5_ArchivalReference` 6/6 round-trip.
- **`2026-12-21`:** Switched from Semantic Versioning to rolling date-stamped tracking (`YYYY-MM-DD` + Git commit SHA).
