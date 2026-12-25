# @module: HarvestMoonBTN.Dev.scripts.mips_r3000a_d5
# @purpose: Two-pass clean-room symbolic MIPS R3000A + COP0 + GTE COP2 assembler for D5
# @depends-on: re, struct, pathlib, typing, mips_r3000a_isa
# @exports: assemble_text, assemble_file, run_isa_selftest

from __future__ import annotations

import re
import struct
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from mips_r3000a_isa import decode_word, encode_insn, eval_const_expr, split_args  # noqa: E402

_LABEL_RE = re.compile(r"^([A-Za-z_.][A-Za-z0-9_.$]*):(?:\s*(.*))?$")
_EQUATE_RE = re.compile(r"^([A-Za-z_.][A-Za-z0-9_.$]*)\s*=\s*(.+)$")
_BLOCK_CMT_RE = re.compile(r"/\*.*?\*/")


def _strip_comment(line: str) -> str:
    no_blk = _BLOCK_CMT_RE.sub("", line)
    in_str, out = False, []
    for i, ch in enumerate(no_blk):
        if ch == '"' and (i == 0 or no_blk[i - 1] != "\\"):
            in_str = not in_str
        elif not in_str and (ch in ("#", ";") or no_blk[i : i + 2] == "//"):
            break
        out.append(ch)
    return "".join(out).strip()


def _parse_str_literal(tok: str) -> bytes:
    s = tok.strip()
    if len(s) < 2 or s[0] != '"' or s[-1] != '"':
        raise ValueError(f"Expected string literal: {tok!r}")
    return bytes(s[1:-1], "latin-1").decode("unicode_escape").encode("latin-1")


def _emit_data(dir_name: str, arg_str: str, syms: dict[str, int] | None) -> bytearray:
    out = bytearray()
    if dir_name in (".ascii", ".asciiz"):
        raw = _parse_str_literal(arg_str)
        out.extend(raw + (b"\x00" if dir_name == ".asciiz" else b""))
        return out
    if dir_name in (".space", ".zero"):
        n = eval_const_expr(arg_str, syms or {})
        out.extend(b"\x00" * n)
        return out
    fmt, sz = {".byte": ("<B", 1), ".half": ("<H", 2), ".word": ("<I", 4)}[dir_name]
    mask = (1 << (sz * 8)) - 1
    for item in split_args(arg_str):
        if item.startswith('"') and dir_name == ".byte":
            out.extend(_parse_str_literal(item))
        else:
            val = (eval_const_expr(item, syms) & mask) if syms is not None else 0
            out.extend(struct.pack(fmt, val))
    return out


def _align_up(val: int, pwr: int) -> int:
    step = 1 << pwr
    return (val + step - 1) & ~(step - 1)


def assemble_text(source: str, default_origin: int = 0) -> tuple[bytes, int, dict[str, int]]:
    """Assemble clean-room MIPS R3000A+GTE symbolic assembly into little-endian raw bytes."""
    stmts: list[tuple[str, str]] = []
    syms: dict[str, int] = {}
    for raw in source.splitlines():
        line = _strip_comment(raw)
        while line:
            if m := _LABEL_RE.match(line):
                stmts.append(("LABEL", m.group(1)))
                line = (m.group(2) or "").strip()
                continue
            if m := _EQUATE_RE.match(line):
                stmts.append(("EQUATE", f"{m.group(1)}={m.group(2).strip()}"))
                break
            parts = line.split(None, 1)
            stmts.append((parts[0], parts[1].strip() if len(parts) > 1 else ""))
            break

    origin: int | None = None
    pc = default_origin
    for kind, arg in stmts:
        if kind == "EQUATE":
            k, v = arg.split("=", 1)
            syms[k] = eval_const_expr(v, syms)
        elif kind == "LABEL":
            syms[arg] = pc
        elif kind == ".org":
            pc = eval_const_expr(arg, syms)
            if origin is None:
                origin = pc
        elif kind in (".section", ".set", ".globl", ".global"):
            continue
        elif kind == ".align":
            pc = _align_up(pc, eval_const_expr(arg, syms))
        elif kind in (".byte", ".half", ".word", ".ascii", ".asciiz", ".space", ".zero"):
            pc += len(_emit_data(kind, arg, None))
        else:
            if origin is None:
                origin = pc
            pc += 4

    base_org = default_origin if origin is None else origin
    buf = bytearray()
    cur_pc = base_org

    def write_at(addr: int, payload: bytes) -> None:
        off = addr - base_org
        if off < 0:
            raise ValueError(f"Address {hex(addr)} precedes origin {hex(base_org)}")
        if off + len(payload) > len(buf):
            buf.extend(b"\x00" * (off + len(payload) - len(buf)))
        buf[off : off + len(payload)] = payload

    for kind, arg in stmts:
        if kind in ("EQUATE", "LABEL", ".section", ".set", ".globl", ".global"):
            continue
        if kind == ".org":
            cur_pc = eval_const_expr(arg, syms)
        elif kind == ".align":
            nxt = _align_up(cur_pc, eval_const_expr(arg, syms))
            if nxt > cur_pc:
                write_at(cur_pc, b"\x00" * (nxt - cur_pc))
            cur_pc = nxt
        elif kind in (".byte", ".half", ".word", ".ascii", ".asciiz", ".space", ".zero"):
            blob = _emit_data(kind, arg, syms)
            write_at(cur_pc, blob)
            cur_pc += len(blob)
        else:
            word = encode_insn(kind, arg, cur_pc, syms)
            write_at(cur_pc, struct.pack("<I", word))
            cur_pc += 4
    return bytes(buf), base_org, syms


def assemble_file(asm_path: Path, default_origin: int = 0) -> tuple[bytes, int, dict[str, int]]:
    """Assemble a .asm file from disk into little-endian bytes."""
    return assemble_text(Path(asm_path).read_text(encoding="utf-8"), default_origin=default_origin)


def run_isa_selftest() -> dict[str, int | bool]:
    """Verify R3000A, COP0, GTE COP2, %hi/%lo carry, and branch encoding round-trips."""
    src = """
TARGET = 0x80028010
    .org 0x80010000
entry:
    lui $a0, %hi(TARGET)
    addiu $a0, $a0, %lo(TARGET)
    lw $v0, 0x10($a0)
    bnez $v0, done
    nop
    jal entry
    addu $v1, $a0, $v0
    break 0, 7
    mfc0 $v0, Status
    mtc0 $v0, Status
    rfe
    rtps
    rtpt
    nclip
    avsz3
    avsz4
    op 1
    gpf 0
    sqr 0
    mvmva 1, 0, 3, 3, 0
    lwc2 $11, 0x8($t0)
    swc2 $25, 0x0($s3)
done:
    jr $ra
    addiu $v0, $zero, 1
"""
    raw, org, syms = assemble_text(src)
    assert org == 0x80010000 and syms["done"] == 0x80010058
    words = [struct.unpack_from("<I", raw, i)[0] for i in range(0, len(raw), 4)]
    expected = [
        0x3C048003, 0x24848010, 0x8C820010, 0x14400012, 0x00000000, 0x0C004000,
        0x00821821, 0x000001CD, 0x40026000, 0x40826000, 0x42000010, 0x4A180001,
        0x4A280030, 0x4B400006, 0x4B58002D, 0x4B68002E, 0x4B78000C, 0x4B90003D,
        0x4AA00428, 0x4A49E012, 0xC90B0008, 0xEA790000, 0x03E00008, 0x24020001,
    ]
    assert words == expected, f"Self-test mismatch: {[hex(x) for x in words]}"
    decoded = [decode_word(w) for w in words]
    assert all(cat != "DataWord" for _, cat in decoded)
    return {"isPassed": True, "wordCount": len(words), "byteCount": len(raw)}
