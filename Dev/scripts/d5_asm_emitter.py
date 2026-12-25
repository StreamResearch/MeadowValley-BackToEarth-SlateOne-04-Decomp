# @module: HarvestMoonBTN.Dev.scripts.d5_asm_emitter
# @purpose: Clean-room symbolized MIPS R3000A+GTE .asm emitter for SLUS_011.15 and 13 overlays
# @depends-on: json, re, struct, pathlib, typing
# @exports: load_symbol_tables, parse_clean_text_s, emit_slus_asm, emit_overlay_asm

from __future__ import annotations

import json
import re
import struct
from pathlib import Path
from typing import Any

_INSN_CMT_RE = re.compile(r"^\s*/\*\s+[0-9A-Fa-f]+\s+[0-9A-Fa-f]{8}\s+[0-9A-Fa-f]{8}\s+\*/\s+(.+)$")
_INLINE_CMT_RE = re.compile(r"/\*.*?\*/")
_HEX_SYM_RE = re.compile(r"^(?:D|FUN|func|jtbl|LAB|T|L)_?([0-9A-Fa-f]{6,8})$")
_SYM_ADDR_RE = re.compile(r"^\s*([A-Za-z_.][A-Za-z0-9_.$]*)\s*=\s*(0x[0-9A-Fa-f]+)")
_IDENT_RE = re.compile(r"[A-Za-z_.][A-Za-z0-9_.$]*")
_SKIP_DIRS = (".include", ".set", ".section", ".align", "nonmatching", "endlabel")


def load_symbol_tables(schemas_dir: Path, asm_root: Path) -> tuple[dict[str, int], dict[tuple[str, int], str], dict[int, str]]:
    """Load address equates and clean-room function/global symbol names from schemas."""
    equates: dict[str, int] = {}
    for mp in sorted(asm_root.rglob("merged_symbol_addrs.txt")):
        for ln in mp.read_text(encoding="utf-8", errors="replace").splitlines():
            if m := _SYM_ADDR_RE.match(ln):
                equates.setdefault(m.group(1), int(m.group(2), 16))

    fn_names: dict[tuple[str, int], str] = {}
    fcat_p = schemas_dir / "functions_catalog.json"
    if fcat_p.is_file():
        raw = json.loads(fcat_p.read_text(encoding="utf-8"))
        for row in (raw if isinstance(raw, list) else (raw.get("functions") or [])):
            if row.get("program") and row.get("name") and row.get("address"):
                fn_names[(str(row["program"]), int(str(row["address"]), 16))] = str(row["name"])

    glob_names: dict[int, str] = {}
    gmap_p = schemas_dir / "globals_map.json"
    if gmap_p.is_file():
        raw_g = json.loads(gmap_p.read_text(encoding="utf-8"))
        for row in (raw_g if isinstance(raw_g, list) else (raw_g.get("globals") or [])):
            if row.get("name") and row.get("address"):
                addr = int(str(row["address"]), 16)
                if addr >= 0x80000000:
                    glob_names.setdefault(addr, str(row["name"]))
    return equates, fn_names, glob_names


def parse_clean_text_s(s_path: Path, start_va: int, prog_name: str, fn_names: dict[tuple[str, int], str]) -> tuple[int, list[str], set[str]]:
    """Extract ONLY symbolic labels and mnemonic operands (ignoring raw hex comment columns)."""
    out, defined, refs = [], set(), set()
    pc = start_va
    for raw in s_path.read_text(encoding="utf-8", errors="replace").splitlines():
        if m := _INSN_CMT_RE.match(raw):
            stmt = _INLINE_CMT_RE.sub("", m.group(1)).strip()
            parts = stmt.split(None, 1)
            op = parts[0]
            arg = parts[1].strip() if len(parts) > 1 else ""
            out.append(f"    {op:<11s} {arg}".rstrip())
            for tok in _IDENT_RE.findall(arg):
                if not tok.startswith(("$", "0x")) and tok not in ("hi", "lo", "Status", "Cause", "EPC"):
                    refs.add(tok)
            pc += 4
            continue
        s = _INLINE_CMT_RE.sub("", raw).split("#", 1)[0].strip()
        if not s or s.startswith(_SKIP_DIRS):
            continue
        if s.startswith(("glabel ", "jlabel ", "alabel ")):
            lbl = s.split(None, 1)[1].strip()
            if lbl not in defined:
                out.append(f"{lbl}:")
                defined.add(lbl)
            clean = fn_names.get((prog_name, pc))
            if clean and clean != lbl and clean not in defined:
                out.append(f"{clean}:")
                defined.add(clean)
        elif s.endswith(":"):
            lbl = s[:-1].strip()
            if lbl not in defined:
                out.append(f"{lbl}:")
                defined.add(lbl)
    return pc, out, refs - defined


def _emit_data_span(lines: list[str], blob: bytes, start_va: int, max_words_per_line: int = 8) -> None:
    if not blob:
        return
    lines.append(f"    .org 0x{start_va:08x}")
    i, n = 0, len(blob)
    while i < n:
        if (start_va + i) & 3 or (n - i) < 4:
            chunk = [f"0x{blob[i]:02x}"]
            i += 1
            while i < n and ((start_va + i) & 3) and len(chunk) < 16:
                chunk.append(f"0x{blob[i]:02x}")
                i += 1
            lines.append(f"    .byte {', '.join(chunk)}")
            continue
        z = i
        while z + 4 <= n and blob[z : z + 4] == b"\x00\x00\x00\x00":
            z += 4
        if z - i >= 16:
            lines.append(f"    .space {z - i}")
            i = z
            continue
        words = []
        while i + 4 <= n and len(words) < max_words_per_line:
            if blob[i : i + 16] == b"\x00" * 16:
                break
            words.append(f"0x{struct.unpack_from('<I', blob, i)[0]:08x}")
            i += 4
        if words:
            lines.append(f"    .word {', '.join(words)}")


def _build_equates_header(title: str, refs: set[str], equates: dict[str, int], glob_names: dict[int, str]) -> list[str]:
    hdr = [f"; Clean-room D5 symbolic MIPS R3000A+GTE assembly for {title}", ""]
    seen_eq: set[str] = set()
    for sym in sorted(refs):
        addr = equates.get(sym)
        if addr is None:
            if m := _HEX_SYM_RE.match(sym):
                addr = int(m.group(1), 16)
        if addr is not None and sym not in seen_eq:
            note = f" ; {glob_names[addr]}" if addr in glob_names else ""
            hdr.append(f"{sym} = 0x{addr:08x}{note}")
            seen_eq.add(sym)
    if seen_eq:
        hdr.append("")
    return hdr


def emit_slus_asm(
    slus_path: Path, asm_dir: Path, out_asm: Path,
    equates: dict[str, int], fn_names: dict[tuple[str, int], str], glob_names: dict[int, str],
) -> int:
    """Emit clean symbolized SLUS_011.15.asm and return assembled instruction count."""
    slus = slus_path.read_bytes()
    t_addr = struct.unpack_from("<I", slus, 0x18)[0]
    t_size = struct.unpack_from("<I", slus, 0x1C)[0]
    segs = []
    for sf in sorted((asm_dir / "SLUS_011.15").glob("seg_*/*.text.s")):
        m = re.search(r"seg_([0-9A-Fa-f]+)", sf.parent.name)
        if m:
            segs.append((int(m.group(1), 16), sf))
    segs.sort(key=lambda x: x[0])

    body: list[str] = []
    _emit_data_span(body, slus[:0x800], t_addr - 0x800)
    cur_va = t_addr
    all_refs: set[str] = set()
    insn_cnt = 0
    for seg_va, sf in segs:
        if seg_va > cur_va:
            _emit_data_span(body, slus[0x800 + (cur_va - t_addr) : 0x800 + (seg_va - t_addr)], cur_va)
        end_va, seg_lines, refs = parse_clean_text_s(sf, seg_va, "SLUS_011.15", fn_names)
        body.append(f"    .org 0x{seg_va:08x}")
        body.extend(seg_lines)
        all_refs.update(refs)
        insn_cnt += (end_va - seg_va) // 4
        cur_va = end_va
    end_all = t_addr + t_size
    if cur_va < end_all:
        _emit_data_span(body, slus[0x800 + (cur_va - t_addr) : 0x800 + t_size], cur_va)

    hdr = _build_equates_header("SLUS_011.15", all_refs, equates, glob_names)
    out_asm.parent.mkdir(parents=True, exist_ok=True)
    out_asm.write_text("\n".join(hdr + body) + "\n", encoding="utf-8", newline="\n")
    return insn_cnt


def emit_overlay_asm(
    ovl_meta: dict[str, Any], exe_path: Path, asm_dir: Path, out_asm: Path,
    equates: dict[str, int], fn_names: dict[tuple[str, int], str], glob_names: dict[int, str],
) -> int:
    """Emit clean symbolized overlay .asm for one A_FILE overlay payload."""
    name = str(ovl_meta["name"])
    ovl_base = int(str(ovl_meta["ovl_base"]), 16)
    ovl_size = int(ovl_meta["ovl_size"])
    exe = exe_path.read_bytes()
    off = 0x800 + (ovl_base - 0x80010000)
    payload = exe[off : off + ovl_size]
    sf = sorted((asm_dir / name).glob("*.text.s"))[0]
    text_start = int(str(ovl_meta["ovl_only_exec_ranges"][0]).split("-")[0], 16)

    body: list[str] = []
    if text_start > ovl_base:
        _emit_data_span(body, payload[: text_start - ovl_base], ovl_base)
    end_va, seg_lines, refs = parse_clean_text_s(sf, text_start, name, fn_names)
    body.append(f"    .org 0x{text_start:08x}")
    body.extend(seg_lines)
    if end_va < ovl_base + ovl_size:
        _emit_data_span(body, payload[end_va - ovl_base :], end_va)

    hdr = _build_equates_header(name, refs, equates, glob_names)
    out_asm.parent.mkdir(parents=True, exist_ok=True)
    out_asm.write_text("\n".join(hdr + body) + "\n", encoding="utf-8", newline="\n")
    return (end_va - text_start) // 4
