# Roadmap

**Versioning:** Rolling / Date-Stamped · **Last Updated:** `2026-12-08` · **Active Focus:** `D3 / S4` | See [CHANGELOG.md](../../CHANGELOG.md) for detailed change history.

## Vision

- **Byte-Exact & Archival Track (`D5_ByteExact`, `D4b` & `S5_ArchivalReference`):** Verified 600-frame PS1 oracle lockstep (`D4b`), clean-room MIPS R3000A+COP0+GTE COP2 14/14 binary match (`D5`), and 6/6 bit-exact container/manual round-trip (`S5`).
- **Public Reference & Downstream `R3` Sync:** Complete public reference milestone paired with downstream `HMBackToNature-Recomp` (`R3` Pure Static) and optional regional revision comparisons.

```mermaid
flowchart LR
    D20261114["2026-11-14: Initial Baseline"] --> D20261117["2026-11-17: .decomp Export & Specs"]
    D20261117 --> D20261118["2026-11-18: 52-Module Clean C & GTE Parity"]
    D20261118 --> D20261208["2026-12-08: D4b Lockstep, D5 Byte-Match & S5 Archival"]
    D20261208 --> NEXT["D3 / S4: Tier Remediation & Downstream R3 Sync"]
```

## Active Milestone: D3 / S4 — Public Reference & Downstream `R3` Sync

- [ ] Advance downstream `HMBackToNature-Recomp` from `R2` to `R3` using the validated `D5`/`S5` `.decomp` bundle and clean-room schemas.
- [ ] Run final human playtest sign-off before public reference sign-off.

## Upcoming Milestones

- **Regional Revisions (`SLPS-02376` / `SLES-02689`):** Comparative offset and dialogue notes for Japanese and European PAL releases.

## Completed Milestones

- [x] **2026-12-08:** Reached verified `D5` (14/14 byte-exact binaries, 202,601 instructions, clean MIPS R3000A+COP0+GTE assembler), `D4b` (600-frame PCSX-Redux+OpenBIOS lockstep + live `reStation` witness + 22/22 D4 parity checks), and `S5` (6/6 bit-exact archival round-trips). ([Notes](../../CHANGELOG.md#2026-12-08))

- [x] **2026-11-18:** Consolidated the C corpus into 52 warning-free modules, preserved all decompilation tiers, and added 12 fixed-point GTE and simulation parity tests. ([Notes](../../CHANGELOG.md#2026-11-18))
- [x] **2026-11-17:** Added clean-room `.decomp` bundle export, modular container decoders, format spec docs, and full public-repo scrubbing. ([Notes](../../CHANGELOG.md#2026-11-17))
- [x] **2026-11-15:** Standardized the 3-folder research layout and decoupled verification scripts from legacy workspace paths. ([Notes](../../CHANGELOG.md#2026-11-15))
- [x] **2026-11-14:** Established the standalone clean-room repository, disc unpacker, and initial C corpus. ([Notes](../../CHANGELOG.md#2026-11-14))

## Icebox

- **Regional Revisions (`SLPS-02376` / `SLES-02689`):** Comparative offset and dialogue notes for Japanese and European PAL releases.
