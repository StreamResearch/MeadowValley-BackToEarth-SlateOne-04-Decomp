# Features

Overview of what this repository supports today. For upcoming work, see [ROADMAP.md](ROADMAP.md).

**Versioning:** Rolling / Date-Stamped · **Last Updated:** `2026-12-08`

## Feature Summary

| Feature | Status | Date Added | Primary Code | What It Does |
| :--- | :--- | :--- | :--- | :--- |
| **Disc Integrity & Unpacker** | `Live` | `2026-11-14` | `Dev/scripts/hmbtn_unpack.py` | Verifies SHA-256 disc checksums and extracts `A_FILE.BIN` overlays. |
| **Container & Save Decoders** | `Live` | `2026-11-17` | `Dev/scripts/hmbtn_*.py` | Parses overlays, sound banks, sprite sheets, `.TIM` images, and diary saves. |
| **Clean C Rewrite (52 Modules)** | `Live` | `2026-11-18` | `Dev/scripts/craftsmanship_*.py` | Reconstructs 3,828 indexed functions into 52 warning-free C modules. |
| **Host GTE & Sim Parity Tests** | `Live` | `2026-12-08` | `Dev/scripts/d4_harness/` | Verifies 22 fixed-point `COP2`, overlay, save, and multi-scene trace checks. |
| **Clean-Room `.decomp` Exporter** | `Live` | `2026-11-17` | `Dev/scripts/export_decomp_bundle.py` | Packages schemas and transforms for `reStation` with zero retail leaks. |
| **Multi-Scene Trace Parity (`D4b`)** | `Live` | `2026-12-08` | `Dev/scripts/run_d4b_lockstep.py` | Verifies 600-frame PS1 oracle lockstep + live `reStation` interpreter witness. |
| **1:1 Byte-Exact Assembler (`D5`)** | `Live` | `2026-12-08` | `Dev/scripts/build_and_verify_d5.py` | Assembles clean-room MIPS R3000A+GTE `.asm` into 14/14 bit-exact binaries. |
| **`S5` Archival Round-Trip (`S5`)** | `Live` | `2026-12-08` | `Dev/scripts/verify_s5_archival.py` | Validates bit-exact container, audio, sprite, save, and manual closure. |

## Capability Details

### Disc Integrity & Unpacker
- **What it does:** Validates user-supplied `SLUS-01115` disc files via full SHA-256 checksums before extraction, failing closed with structured JSON when media is missing.
- **Entry Points:** [hmbtn_unpack.py](../scripts/hmbtn_unpack.py), [standalone_integrity.json](../schemas/standalone_integrity.json)
- **Tests:** [verify_stage0_stage1.py](../scripts/verify_stage0_stage1.py)

### Container & Save Decoders
- **What it does:** Pure-stdlib Python modules for inspecting Slot A/B overlays, `pBAV`/`pQES` audio banks, `0x0E` sprite packs, `.TIM`/PNG textures, and XOR-obfuscated memory card diary saves.
- **Entry Points:** [hmbtn_overlays.py](../scripts/hmbtn_overlays.py), [hmbtn_sound.py](../scripts/hmbtn_sound.py), [hmbtn_sprites.py](../scripts/hmbtn_sprites.py), [hmbtn_save_diary.py](../scripts/hmbtn_save_diary.py)
- **Tests:** [test_hmbtn_parsers.py](../scripts/tests/test_hmbtn_parsers.py)

### Clean C Rewrite & Host Parity
- **What it does:** Materializes side-by-side decompilation snapshots (raw lifts through clean-source C), consolidates all 3,828 functions into 52 cohesive C modules compiled with `-Wall -Wextra -Wno-unused-parameter` (0 warnings), and runs 12 deterministic `Q12` GTE and simulation parity checks.
- **Entry Points:** [materialize_decomp_tiers.py](../scripts/materialize_decomp_tiers.py), [build_and_verify_d4.py](../scripts/build_and_verify_d4.py), [hm_gte_cop2.h](../scripts/d4_harness/hm_gte_cop2.h)
- **Tests:** [verify_track_d4.py](../scripts/verify_track_d4.py), [parity_sim_and_gte_tests.c](../scripts/d4_harness/parity_sim_and_gte_tests.c)

### Clean-Room `.decomp` Exporter & Technical Manuals
- **What it does:** Exports a validated `.decomp` archive containing only clean-room schemas, headers, and Python transforms, backed by format specifications and empirical findings docs.
- **Entry Points:** [export_decomp_bundle.py](../scripts/export_decomp_bundle.py), [SPECIFICATIONS.md](SPECIFICATIONS.md), [FINDINGS.md](FINDINGS.md)
- **Tests:** [test_hmbtn_decomp_cleanroom.py](../scripts/tests/test_hmbtn_decomp_cleanroom.py)
