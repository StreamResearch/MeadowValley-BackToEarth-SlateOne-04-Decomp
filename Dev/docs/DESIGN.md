# Research & Investigation Design: HarvestMoonBackToNature-PlayStation

- **Design Profile:** `RESEARCH_LAB` (`LAB`)
- **Current Shipped Baseline:** `v0.2.1` (`Implemented`)
- **Active Target Horizon:** `v0.2.1` (`Locked for v0.2.1`)
- **Charter & Roadmap Anchors:** [CHARTER.md](CHARTER.md) · [ROADMAP.md](../../ROADMAP.md) · [ARCHITECTURE.md](ARCHITECTURE.md)

---

## 1. Product Vision & Core Capabilities

Clean-room MIPS32 decompilation research, binary format specifications, and portable `.decomp` package for `SLUS-01115`.

### Shipped & Scoped Capability Pillars
- [x] **Clean C Rewrite & Subsystem Parity** — All 3,828 indexed functions (52 logical modules) compile cleanly with zero warnings alongside 12 deterministic fixed-point GTE and simulation checks.
- [ ] **Execution Parity Lockstep Traces** — Multi-scene frame-by-frame RAM lockstep against a verified PlayStation reference emulator.
- [ ] **1:1 Byte-Exact Matching** — Instruction-exact matching against the original executable and 13 overlays (`0 / 3,828` functions).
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
