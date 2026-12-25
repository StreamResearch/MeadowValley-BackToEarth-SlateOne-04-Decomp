# Stage 5: `D4b` Execution Parity, `D5_ByteExact` & `S5` Archival Reference

**Version:** `0.2.2` (`2026-12-08`) · **Tracks:** `D4` (`D4b`) · `D5` (`14/14` Binaries) · `S5` (`6/6` Round-Trips)

---

## 1. Deterministic `D4` Trace Recorder (`22/22` Host Parity)

- **Harness Expansion (`Dev/scripts/d4_harness/`):** Pairs existing fixed-point `Q12` `COP2` geometry and core simulation checks (`12/12`) with overlay Slot A/B transitions, NPC affection daily stepping (`p11_core_step_daily_npc_affection`), `0x0E` sprite frame progression (`hm_sprite_step_0x0e_frame`), diary calendar packing (`18/22`), and four deterministic multi-frame FNV-1a trace scenes (`day1_ranch_intro`, `town_festival`, `crop_growth`, `diary_save_load` across `8` frames).
- **Cross-Platform Pass 2 (`build_and_verify_d4.py`):** Compiles `52` logical `.c` modules + `globals_defs.c` -> `53` ELF32 MIPS `.o` objects (`2,895,210` B archive, `0` errors, `0` warnings under `-Wall -Wextra -Wno-unused-parameter`) alongside host LP32 parity runner (`x86-linux-musl` on Linux, `x86-windows-gnu` on Windows) checking [d4_trace_fixtures.json](../../schemas/d4_trace_fixtures.json) (`22/22` PASS).

---

## 2. `D4b` 600-Frame PS1 Oracle Lockstep & `reStation` Witness

- **Oracle Execution (`run_d4b_lockstep.py`, `d4b_oracle_bridges.py`):** Boots retail `SLUS-01115` disc track + OpenBIOS cleanly in headless `PCSX-Redux` (`-loadexe`, `-interpreter`, `-softgpu`, `-no-softgputhreaded`, `-fastboot`), driving identical pad overrides across `5` gameplay windows (`1..120` boot/BIOS init, `121..240` title & `A_FILE` load, `241..360` ranch intro, `361..480` farm tools & clock, `481..600` diary overlay & save).
- **Zero-Frame Divergence:** Compares every frame state digest between retail `Corpus/standalone/disc/files/SLUS_011.15` and the rebuilt `Corpus/work/d5_build/disc/files/SLUS_011.15` (`600/600` frames matched, `0` mismatched frames), verifies all `4` clean-source trace scenes offline, and runs live `reStation` / `reSlate` interpreter validation (`80,384` words, `pc0 = 0x80011278`, `byteMatch = true`).
- **Contract Output (`Dev/schemas/d4b_lockstep_report.json`):** Uses strictly camelCase Standard-18 JSON keys (zero underscore or legacy property names) accepted by both upstream `R&D` `tier_verifier` and `PsxParityAndByteMatchVerifier.VerifyD4bLockstepFile`.

---

## 3. Clean-Room `D5_ByteExact` Assembler (`14/14` Binary SHA-256)

- **Pure-Stdlib R3000A + COP0 + GTE (`COP2`) Assembler (`mips_r3000a_isa.py`, `mips_r3000a_d5.py`):** Implements R/I/J instructions, `COP0` status/exception instructions (`mfc0`, `mtc0`, `rfe`), full PlayStation `COP2` `GTE` vector/matrix commands (`rtps`, `rtpt`, `nclip`, `avsz3`, `avsz4`, `op`, `gpf`, `sqr`, `mvmva`, `lwc2`, `swc2`), `%hi`/`%lo` sign-carry relocation arithmetic, and a built-in `24`-instruction selftest (`96` B).
- **Clean-Room Assembly Tier (`d5_asm_emitter.py`, `build_and_verify_d5.py`):** Emits clean symbolized `.asm` sources (`SLUS_011.15.asm` + `13` overlay `.asm` modules, `0` raw hex comment leaks) under gitignored `Corpus/tiers/D5_ByteExact/`, assembles each image independently (`202,601` instructions total), links overlays via `hmbtn_unpack.build_linked_overlay_exe`, and certifies `14/14` SHA-256 matches (`0` mismatched bytes) in [d5_byte_match.json](../../schemas/d5_byte_match.json).

---

## 4. `S5` Archival Reference & Cumulative Verification

- **Bit-Exact Round-Trip (`verify_s5_archival.py`, [s5_gold_report.json](../../schemas/s5_gold_report.json)):** Certifies `6/6` round-trips (`0` mismatched bytes, `0` unresolved spec fields): `A_FILE.HDT/.BIN` (`32` partitions, `133,935,104` B), all `13/13` overlay links, `Part 9` audio (`39` `VAB` + `36` `SEQ` + `4` `XA`), sprites/textures (`52` `0x0E` banks + `12` `.TIM`), `251`-block (`31,877` B) `3`-tier XOR diary save pack/unpack with tamper rejection, and `68/68` spec closure across the 4-doc manual shelf.
- **Unified Regression Gate (`verify_track_d5.py`, `test_hmbtn_d5_s5.py`):** Enforces cumulative `D0–D5` / `S0–S5` manifest honesty, Standard 18 report hygiene, `<= 250` code SLOC (`<= 400` raw lines), clean Git status, `clangd` 0-error checking, optional `R&D` `tier_verifier`, and `20/20` unit tests (`--offline-synthetic` & live `Corpus/`).
