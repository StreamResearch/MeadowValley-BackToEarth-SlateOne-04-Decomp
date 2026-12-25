# Project Charter: HarvestMoonBackToNature-PlayStation

- **Studio / Group:** `Research`
- **Project Lead:** `Stream`
- **Role & Cluster:** `research` · `Research Tracks` (`LAB`)
- **Versioning:** `Rolling / Date-Stamped` · **Last Updated:** `2026-12-08`
- **Last Reviewed:** `2026-12-08`

---

## 1. Identity & Mission

Clean-room MIPS32 decompilation research, binary format specifications, and portable `.decomp` package for `SLUS-01115`.

### Core Value Pillars
- [x] **Clean C Rewrite & Subsystem Parity** — All 3,828 indexed functions (52 logical modules) compile cleanly with zero warnings alongside 22 deterministic fixed-point GTE, simulation, and multi-scene trace checks.
- [x] **Execution Parity Lockstep Traces (`D4b`)** — 600-frame multi-scene RAM lockstep verified in headless PCSX-Redux + OpenBIOS with live `reStation` interpreter witness.
- [x] **1:1 Byte-Exact Matching (`D5`) & `S5` Archival** — Clean-room MIPS R3000A+COP0+GTE COP2 assembly reproduces `14 / 14` binaries (`0` mismatched bytes) alongside `6 / 6` bit-exact container round-trips.
- **Clean C Rewrite:** 3,828 indexed functions (2,575 game functions and 1,253 runtime SDK symbols) organized into 52 cohesive C modules that compile cleanly with zero warnings.
- **Container & Save Decoders:** Python tools for unpacking `A_FILE.BIN` overlays, audio banks, sprite sheets, and XOR-obfuscated memory card saves.

---

## 2. Explicit Non-Goals & Hard Boundaries

1. **Strict Clean-Room & BYO-Media Boundary:** Never store, commit, or redistribute retail ROMs, disc images, BIOS dumps, proprietary SDK headers, or copyrighted assets; users supply legally owned media locally.
2. **Zero Scope Creep Inside Active Milestones:** Secondary ideas and post-milestone enhancements route to Upcoming Milestones or the Icebox in [ROADMAP.md](ROADMAP.md) rather than destabilizing active builds.
3. **Zero Silent Secret or PII Exposure:** Credentials, tokens, and workstation-private paths remain strictly outside version control and release packages.

---

## 3. Engineering & Design Heuristics

- Reuse proven studio SDKs (`Foundation`, `OddlotKit`, `reEngine`) and clean modular slices (`<= 250–400` code-only SLOC) before introducing net-new infrastructure.
- Keep documentation (`README.md`, `FEATURES.md`, `ROADMAP.md`, `CHANGELOG.md`, and `Dev/docs/`) synchronized in lockstep with shipped code on every version cut.

---

## Department Ownership & Delegation (Tier 3 Project Roster)

Inherits Tier 1 (`47_DEPARTMENTS_AND_OWNERSHIP.md`) and Studio Tier 2 (`Research/_ResearchBible/R08_DEPARTMENTS_AND_OWNERSHIP.md`). Strictly 1 Accountable Lead per active department; unused departments carry an explicit `N/A` reason.

| ID | Department | 1 Accountable Lead | Delegated Sub-Duties & Helpers |
| :--- | :--- | :--- | :--- |
| `DEP-01` | Executive Vision & Governance (EXEC) | Stream | Portfolio ops rollup & compliance prep (Miles) |
| `DEP-02` | Project Management & Scheduling (PM) | Stream | Milestone pacing & state parity (Miles) |
| `DEP-03` | Research, R&D & Prior Art (RND) | Miles | Genre/product direction & greenlight calls (Stream) |
| `DEP-04` | Product & Game Design (DESIGN) | Stream | Living DESIGN*.md stewardship & systems math (Miles) |
| `DEP-05` | World, Narrative & Copy (NARRATIVE) | N/A — Clean-room technical specification | No narrative layer |
| `DEP-06` | Visual Art & Brand (ART) | N/A — Non-visual research/documentation/CLI target | Handled at studio _Marketing/_Assets tier |
| `DEP-07` | Audio & AV Signal (AUDIO) | N/A — No dedicated audio pipeline | No runtime audio subsystem |
| `DEP-08` | UI/UX & Controls (UX) | N/A — Headless schema/documentation repository | CLI and Markdown surfaces only |
| `DEP-09` | Systems & Software Architecture (ARCH) | Miles | Architectural scope & boundary review (Stream) |
| `DEP-10` | Core Engineering & Builds (ENG) | Miles | Zero-warning 250/400/600 SLOC builds; milestone sign-off (Stream) |
| `DEP-11` | Data, Schemas & Persistence (DATA) | Miles | Schema collision /grill-me decisions (Stream) |
| `DEP-12` | Performance & Optimization (PERF) | Miles | Target hardware & performance budget sign-off (Stream) |
| `DEP-13` | Quality Assurance & Testing (QA) | Miles | Stage 2 Sandbox E2E & 2-tier logs; v1.0.0 playtest sign-off (Stream) |
| `DEP-14` | Security, Clean-Room & Bible Gates (SEC_GOV) | Miles | Public visibility flips & exception sign-off (Stream) |
| `DEP-15` | Release Engineering & Packaging (REL) | Miles | Release push approval on gated/public repos (Stream) |
| `DEP-16` | Documentation & Knowledge (DOCS) | Miles | Root Quartet, Manual Shelf & manual Notion syncs (Stream) |
| `DEP-17` | Website & Storefronts (WEB_STORE) | Miles | Storefront pricing & reveal approval (Stream) |
| `DEP-18` | Marketing, Positioning & PR (MKT) | Miles | Trailers, positioning & Reveal Gate sign-off (Stream) |
| `DEP-19` | Socials, Community & Merch (SOC_COMM) | Miles | Explicit publish/blast & merch SKU approval (Stream) |
| `DEP-20` | Pre-Launch Analysis & Readiness (PRE_LAUNCH) | N/A — Non-commercial research/documentation hub | Evaluated upon Stage 3 graduation |
| `DEP-21` | Post-Launch Analysis & Live Support (POST_LAUNCH) | N/A — Non-commercial research/documentation hub | Issue intake via repository reports |
| `DEP-22` | Legal, Finance & Business Ops (BIZ_LEGAL) | Miles | Bank/payout execution, filings & legal signatures (Stream) |
