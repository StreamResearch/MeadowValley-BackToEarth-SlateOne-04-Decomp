# HarvestMoonBackToNature-PlayStation — Empirical Findings & Discovery Hub

**Version:** `0.2.2` (`2026-12-08`) · **Axis:** `decomp` (`D5 [D4b Execution Parity] / S5 / R2`) · **Serial:** `SLUS-01115`

---

## 1. Empirical Findings Routing Table

This hub indexes the three deep empirical findings spokes under `Dev/docs/findings/` alongside the stage documentation under `Dev/docs/stages/`, consolidating verified PlayStation 1 (`SLUS-01115`) hardware layouts, simulation algorithms, and `D4.craftsmanship` lifting breakthroughs.

| Findings Spoke | Primary Scope | Verified Artifacts & Targets |
| :--- | :--- | :--- |
| [dual-slot-overlay-and-afile-streaming.md](findings/dual-slot-overlay-and-afile-streaming.md) | `SLUS_011.15` memory geometry, `A_FILE.HDT/BIN` (`32` partitions), `22` `0x800145F0` callers, `Slot A` + `Part 11` / `Slot B` co-residency, `48` `hm_res_*` exports | `hmbtn_unpack.py`, `hmbtn_overlays.py`, `d4_symbol_overrides.json` |
| [farm-simulation-rng-and-event-bitsets.md](findings/farm-simulation-rng-and-event-bitsets.md) | `0x41C64E6D` LCG PRNG, bit-addressed event/heart flags, `HmCalendarClock`, `HmPlayerState`, tool/stamina/fishing math, `37` NPC affection, `Q12` `COP2` GTE | `p11_entry_and_tool_stamina.c`, `render_gte_transforms.c`, `hm_gte_cop2.h`, `parity_sim_and_gte_tests.c` |
| [d4-craftsmanship-and-mips-abi-normalization.md](findings/d4-craftsmanship-and-mips-abi-normalization.md) | PS1 `MIPS32 LE` `LP32` ABI, pre-assembly P-code lowering (`._off_sz_`, `undefined1 [2|4]`), `52`-module logical TU consolidation & `D4_CleanSource` (`D4a`) | `craftsmanship_d4_normalizer.py`, `craftsmanship_d4_{helpers,unfold_chunk,ast_cleaner,type_gates}.py`, `patch_ps1_reexport_and_compat.py` |

- **Stage Pipeline Guides (`Dev/docs/stages/`):** [01 Call Graph & Clusters](stages/01-stage1-callgraph-and-clusters.md) · [02 Structs, Globals & Anchors](stages/02-stage2-structs-globals-and-anchors.md) · [03 Function Naming](stages/03-stage3-function-naming.md) · [04 Readable Codebase Guide](stages/04-stage4-readable-codebase-guide.md) · [05 D4 MIPS Build & Parity](stages/05-stage4-d4-mips-build-and-parity.md) · [06 D4b Lockstep, D5 Byte-Match & S5 Archival](stages/06-stage5-d4b-d5-and-s5-archival.md).

---

## 2. Executive Synthesis (`v0.2.2`)

- **Clean-Room Media & Full SHA-256 Gate:** Baseline files in gitignored `Corpus/standalone/` (`SLUS_011.15` `323,584` B, `A_FILE.HDT` `132` B, `A_FILE.BIN` `133,935,104` B, `STR/01..04.XA`, and `13` synthesized overlay EXEs) are verified end-to-end with zero size-skip caps ([standalone_integrity.json](../schemas/standalone_integrity.json)).
- **Dual-Slot Architecture & `48` Uncataloged Resident Helpers:** Eleven overlays target **Slot A** (`0x800B7E20`) while **Parts 15 & 30** execute simultaneously in **Slot B** (`0x8012DDE8`) above co-resident **Part 11** (`0x800BBC34..0x80121780`). Across overlay C sources, `48` previously uncataloged `FUN_800*` calls (`491` sites) resolve to `hm_res_*` declarations in [d4_symbol_overrides.json](../schemas/d4_symbol_overrides.json).
- **True `52`-Module `D4_CleanSource`, `D5_ByteExact` & Tier Preservation (`D1..D5`):** Distinct `Corpus/tiers/{D1_Raw,D2_Structured,D3_Mapped,D4_CleanSource,D5_ByteExact}/` snapshots materialized by [materialize_decomp_tiers.py](../scripts/materialize_decomp_tiers.py) pair clean idiomatic C (`52` modules, `0` tells, `0` warnings) with symbolized clean-room `.asm` (`D5_ByteExact/`, `0` raw hex comments) that assembles all `14/14` binaries (`202,601` instructions, `0` mismatched bytes) matching retail SHA-256 digests 1:1.
- **Deterministic `Q12` `COP2` + `D4b` Oracle Lockstep & `S5` Archival:** [d4_trace_log.h](../scripts/d4_harness/d4_trace_log.h) + [parity_overlay_and_trace_tests.c](../scripts/d4_harness/parity_overlay_and_trace_tests.c) extend host parity to `22/22` assertions (`4` multi-frame scenes), [run_d4b_lockstep.py](../scripts/run_d4b_lockstep.py) certifies `600/600` identical frames in headless PCSX-Redux + OpenBIOS alongside live `reStation` interpreter witness (`80,384` words, `byteMatch=True`), and [verify_s5_archival.py](../scripts/verify_s5_archival.py) verifies `6/6` archival round-trips (`0` mismatched bytes).

---

## 3. Consolidated Hardware & Format Highlights

| Subsystem | Key Empirical Finding | Source Evidence |
| :--- | :--- | :--- |
| **PS-X Boot & Arena** | `pc0 = 0x80011278`, `t_addr = 0x80010000`, `t_size = 0x4E800` (`321,536` B); high-RAM free delta `0x00127000` (`0x801F0000 - 0x800C9000`) | [hmbtn_overlays.py](../scripts/hmbtn_overlays.py), [parity_core_sys_tests.c](../scripts/d4_harness/parity_core_sys_tests.c) |
| **`A_FILE.HDT` Invariant** | `33` LE `uint32` byte offsets (all `0x800` sector-aligned, terminating at `133,935,104` B = `65,398` sectors) across `32` partitions | [afile-and-overlays.md](specifications/afile-and-overlays.md) |
| **Audio (`Part 9` + `XA`)** | `39` `pBAV` VABp soundbanks + `36` big-endian `pQES` SEQ tracks indexed by `g_audio_spu_tick_vab_async_prepare_table`; `4` `2,336`-B Mode 2 Form 2 `STR/*.XA` files | [sound-vab-seq-xa.md](specifications/sound-vab-seq-xa.md) |
| **Sprites & `.TIM` VRAM** | `52` chained `0x0E` packs (`5` subtables + `0x100D` VRAM tail) across Parts `14,18,20,22,24,26`; `12` `4bpp` `.TIM`s in Part `16` | [sprites-0x0e-and-tim.md](specifications/sprites-0x0e-and-tim.md) |
| **Diary Save & XOR** | `BASLUS-01115-FARM0..3` (`0x8000` B): `251` x `128`-B parity blocks -> `+0x0238` combined XOR -> `+0x027F` summary XOR; `201`-block (`25,527`-B) stream | [save-diary-calendar-affection.md](specifications/save-diary-calendar-affection.md) |
| **Sim & `COP2` Math** | `0x41C64E6D` LCG (`0x80012A34`), `0x8006C870` event bitset, tool/stamina/fishing math (`0x800CB0B0..0x800CD5BC`), `37` NPC affection, `Q12` `FLAG` `0x80000000` | [farm-simulation-rng-and-event-bitsets.md](findings/farm-simulation-rng-and-event-bitsets.md) |
| **Clean-Room Hygiene** | `call_graph.json` emits `"strings": []` (`106` non-empty arrays cleared); `Dev/schemas/types/*.h` (`4e / 21t / 57s`) scrubbed of vendor prose & raw `DAT_80*` | [stage1_indexer.py](../scripts/stage1_indexer.py), [d4-craftsmanship-and-mips-abi-normalization.md](findings/d4-craftsmanship-and-mips-abi-normalization.md) |

---

## 4. Empirical Validation Ledger (`v0.2.2` — `D5 [D4b] / S5 / R2`)

| Verification Check | Measured Result | Reference Artifact |
| :--- | :--- | :--- |
| **MIPS ELF32 Static Build (`Pass 1`)** | `52/52` logical `.c` + `globals_defs.c` = `53` ELF32 MIPS `.o`, `0` errors / `0` `-Wall -Wextra` warnings -> `libharvest_moon_btn_d4.a` (`2,895,210` B) | [d4_build_report.json](../schemas/d4_build_report.json) |
| **Host LP32 + Q12 GTE + Trace Parity (`Pass 2`)** | `22/22` assertions (`8` media/kernel/CD-XA + `6` Q12 GTE/sim + `4` overlay/affection + `4` scene traces matching `d4_trace_fixtures.json`) | [build_and_verify_d4.py](../scripts/build_and_verify_d4.py), [d4_trace_fixtures.json](../schemas/d4_trace_fixtures.json) |
| **`D4b` PS1 Oracle Lockstep & Witness** | `600/600` frames across 5 scenes in PCSX-Redux + OpenBIOS (`0` mismatched frames) + `reStation` interpreter witness (`80,384` words `byteMatch=True`) | [d4b_lockstep_report.json](../schemas/d4b_lockstep_report.json), [run_d4b_lockstep.py](../scripts/run_d4b_lockstep.py) |
| **`D5_ByteExact` 14/14 Binary Match** | `14/14` clean-room `.asm` rebuilt (`SLUS_011.15` + `13` overlays, `202,601` instructions, `0` mismatched bytes, exact SHA-256) | [d5_byte_match.json](../schemas/d5_byte_match.json), [build_and_verify_d5.py](../scripts/build_and_verify_d5.py) |
| **`S5` Gold Reference & Unit Tests** | `6/6` archival round-trips (`0` diff bytes, `68/68` mapped spec fields, `0` unresolved), `0` `clangd`/tell issues, `20/20` unit tests PASS | [s5_gold_report.json](../schemas/s5_gold_report.json), [verify_track_d5.py](../scripts/verify_track_d5.py) |

---

## 5. Open Horizons (`v1.0.0+`)

- **`v1.0.0` (Public Gold Cut & Downstream `R3` Pure Static):** Hand off verified `D5`/`S5` `.decomp` bundle and clean-room specs to advance `HMBackToNature-Recomp` (`R2 -> R3`) alongside final human playtest sign-off and optional PAL/NTSC-J comparative offsets.
