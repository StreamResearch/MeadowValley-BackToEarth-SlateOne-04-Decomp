# @module: HarvestMoonBTN.Dev.scripts.mips_r3000a_isa
# @purpose: Clean-room MIPS-I R3000A + COP0 + PS1 GTE COP2 instruction encoder and decoder
# @depends-on: re
# @exports: GPR_MAP, COP0_MAP, split_args, parse_reg, eval_const_expr, encode_insn, decode_word

from __future__ import annotations

import re

_GPR_NAMES = (
    "zero", "at", "v0", "v1", "a0", "a1", "a2", "a3",
    "t0", "t1", "t2", "t3", "t4", "t5", "t6", "t7",
    "s0", "s1", "s2", "s3", "s4", "s5", "s6", "s7",
    "t8", "t9", "k0", "k1", "gp", "sp", "fp", "ra",
)
GPR_MAP = {f"${n}": i for i, n in enumerate(_GPR_NAMES)}
GPR_MAP.update({f"${i}": i for i in range(32)})
GPR_MAP["$s8"] = 30
COP0_MAP = {
    **{f"${i}": i for i in range(32)},
    "Index": 0, "Random": 1, "EntryLo0": 2, "Context": 4, "BadVAddr": 8,
    "Count": 9, "EntryHi": 10, "Compare": 11, "Status": 12, "Cause": 13,
    "EPC": 14, "PRId": 15, "Config": 16,
}

_R_ALU3 = {"add": 0x20, "addu": 0x21, "sub": 0x22, "subu": 0x23, "and": 0x24, "or": 0x25, "xor": 0x26, "nor": 0x27, "slt": 0x2A, "sltu": 0x2B}
_R_SHIFTV = {"sllv": 0x04, "srlv": 0x06, "srav": 0x07}
_R_SHIFT = {"sll": 0x00, "srl": 0x02, "sra": 0x03}
_R_HILO_RD = {"mfhi": 0x10, "mflo": 0x12}
_R_HILO_RS = {"mthi": 0x11, "mtlo": 0x13}
_R_MULDIV = {"mult": 0x18, "multu": 0x19, "div": 0x1A, "divu": 0x1B}
_I_ALU = {"addi": 0x08, "addiu": 0x09, "slti": 0x0A, "sltiu": 0x0B, "andi": 0x0C, "ori": 0x0D, "xori": 0x0E}
_I_MEM = {"lb": 0x20, "lh": 0x21, "lwl": 0x22, "lw": 0x23, "lbu": 0x24, "lhu": 0x25, "lwr": 0x26, "sb": 0x28, "sh": 0x29, "swl": 0x2A, "sw": 0x2B, "swr": 0x2E, "lwc2": 0x32, "swc2": 0x3A}
_BR2 = {"beq": 0x04, "bne": 0x05}
_BR1 = {"blez": 0x06, "bgtz": 0x07}
_REGIMM = {"bltz": 0x00, "bgez": 0x01, "bltzal": 0x10, "bgezal": 0x11}
_COP0_RS = {"mfc0": 0x00, "cfc0": 0x02, "mtc0": 0x04, "ctc0": 0x06}
_COP2_RS = {"mfc2": 0x00, "cfc2": 0x02, "mtc2": 0x04, "ctc2": 0x06}
_GTE_FIXED = {"rtps": 0x4A180001, "rtpt": 0x4A280030, "nclip": 0x4B400006, "avsz3": 0x4B58002D, "avsz4": 0x4B68002E}
_GTE_SF = {"op": 0x4B70000C, "gpf": 0x4B90003D, "gpl": 0x4BA0003E, "sqr": 0x4AA00428}
_MEM_OP_RE = re.compile(r"^(.*)\(([^()]+)\)$")
_RELOC_RE = re.compile(r"^%(hi|lo)\((.+)\)$")
_TOK_RE = re.compile(r"0x[0-9A-Fa-f]+|-?\d+|[A-Za-z_.][A-Za-z0-9_.$]*|>>|<<|[()+\-&|^]")


def split_args(arg_str: str) -> list[str]:
    """Split comma-separated assembly operands while respecting parentheses."""
    if not arg_str.strip():
        return []
    out, cur, depth = [], [], 0
    for ch in arg_str:
        if ch == "(":
            depth += 1
        elif ch == ")" and depth > 0:
            depth -= 1
        if ch == "," and depth == 0:
            out.append("".join(cur).strip())
            cur = []
        else:
            cur.append(ch)
    if cur:
        out.append("".join(cur).strip())
    return [x for x in out if x]


def parse_reg(tok: str, reg_map: dict[str, int] = GPR_MAP) -> int:
    t = tok.strip()
    if t not in reg_map:
        raise ValueError(f"Unknown register: {tok!r}")
    return reg_map[t]


def eval_const_expr(expr: str, syms: dict[str, int]) -> int:
    """Evaluate clean-room integer/symbol arithmetic without eval()."""
    s = expr.strip()
    if s in syms:
        return syms[s]
    try:
        return int(s, 0)
    except ValueError:
        pass
    toks = _TOK_RE.findall(s)
    pos = [0]

    def peek() -> str | None:
        return toks[pos[0]] if pos[0] < len(toks) else None

    def atom() -> int:
        t = peek()
        if t is None:
            raise ValueError(f"Unexpected end of expr: {expr!r}")
        if t == "(":
            pos[0] += 1
            v = parse_bit()
            if peek() != ")":
                raise ValueError(f"Unclosed '(' in {expr!r}")
            pos[0] += 1
            return v
        if t in ("+", "-"):
            pos[0] += 1
            return -atom() if t == "-" else atom()
        pos[0] += 1
        if t in syms:
            return syms[t]
        return int(t, 0)

    def parse_add() -> int:
        v = atom()
        while peek() in ("+", "-"):
            op = toks[pos[0]]; pos[0] += 1
            r = atom()
            v = v + r if op == "+" else v - r
        return v

    def parse_shift() -> int:
        v = parse_add()
        while peek() in ("<<", ">>"):
            op = toks[pos[0]]; pos[0] += 1
            r = parse_add()
            v = (v << r) if op == "<<" else (v >> r)
        return v

    def parse_bit() -> int:
        v = parse_shift()
        while peek() in ("&", "|", "^"):
            op = toks[pos[0]]; pos[0] += 1
            r = parse_shift()
            v = (v & r) if op == "&" else ((v | r) if op == "|" else (v ^ r))
        return v

    val = parse_bit()
    if pos[0] != len(toks):
        raise ValueError(f"Invalid token in expr: {expr!r}")
    return val


def _eval_imm(expr: str, syms: dict[str, int]) -> int:
    s = expr.strip()
    if m := _RELOC_RE.match(s):
        val = eval_const_expr(m.group(2), syms)
        return ((val + 0x8000) >> 16) & 0xFFFF if m.group(1) == "hi" else (val & 0xFFFF)
    return eval_const_expr(s, syms)


def _branch_off(target_expr: str, pc: int, syms: dict[str, int]) -> int:
    tgt = eval_const_expr(target_expr, syms)
    diff = tgt - (pc + 4)
    if (diff & 3) != 0:
        raise ValueError(f"Unaligned branch target {hex(tgt)} from {hex(pc)}")
    off = diff >> 2
    if off < -0x8000 or off > 0x7FFF:
        raise ValueError(f"Branch out of range: {off}")
    return off & 0xFFFF


def encode_insn(op: str, arg_str: str, pc: int, syms: dict[str, int]) -> int:
    """Encode one symbolic MIPS-I / COP0 / GTE COP2 instruction into a 32-bit word."""
    mn = op.lower()
    args = split_args(arg_str)
    if mn == "nop":
        return 0
    if mn == "rfe":
        return 0x42000010
    if mn == "move":
        return (parse_reg(args[1]) << 21) | (parse_reg(args[0]) << 11) | 0x21
    if mn == "negu":
        return (parse_reg(args[1]) << 16) | (parse_reg(args[0]) << 11) | 0x23
    if mn in _R_ALU3:
        return (parse_reg(args[1]) << 21) | (parse_reg(args[2]) << 16) | (parse_reg(args[0]) << 11) | _R_ALU3[mn]
    if mn in _R_SHIFTV:
        return (parse_reg(args[2]) << 21) | (parse_reg(args[1]) << 16) | (parse_reg(args[0]) << 11) | _R_SHIFTV[mn]
    if mn in _R_SHIFT:
        sa = _eval_imm(args[2], syms) & 0x1F
        return (parse_reg(args[1]) << 16) | (parse_reg(args[0]) << 11) | (sa << 6) | _R_SHIFT[mn]
    if mn == "jr":
        return (parse_reg(args[0]) << 21) | 0x08
    if mn == "jalr":
        rd, rs = (31, parse_reg(args[0])) if len(args) == 1 else (parse_reg(args[0]), parse_reg(args[1]))
        return (rs << 21) | (rd << 11) | 0x09
    if mn == "syscall":
        code = (_eval_imm(args[0], syms) & 0xFFFFF) if args else 0
        return (code << 6) | 0x0C
    if mn == "break":
        c1 = (_eval_imm(args[0], syms) & 0x3FF) if len(args) >= 1 else 0
        c2 = (_eval_imm(args[1], syms) & 0x3FF) if len(args) >= 2 else 0
        return (c1 << 16) | (c2 << 6) | 0x0D
    if mn in _R_HILO_RD:
        return (parse_reg(args[0]) << 11) | _R_HILO_RD[mn]
    if mn in _R_HILO_RS:
        return (parse_reg(args[0]) << 21) | _R_HILO_RS[mn]
    if mn in _R_MULDIV:
        rs, rt = (parse_reg(args[1]), parse_reg(args[2])) if len(args) == 3 else (parse_reg(args[0]), parse_reg(args[1]))
        return (rs << 21) | (rt << 16) | _R_MULDIV[mn]
    if mn in ("j", "jal"):
        tgt = eval_const_expr(args[0], syms)
        return ((0x02 if mn == "j" else 0x03) << 26) | ((tgt >> 2) & 0x03FFFFFF)
    if mn == "b":
        return (0x04 << 26) | _branch_off(args[0], pc, syms)
    if mn in ("beqz", "bnez"):
        opc = 0x04 if mn == "beqz" else 0x05
        return (opc << 26) | (parse_reg(args[0]) << 21) | _branch_off(args[1], pc, syms)
    if mn in _BR2:
        return (_BR2[mn] << 26) | (parse_reg(args[0]) << 21) | (parse_reg(args[1]) << 16) | _branch_off(args[2], pc, syms)
    if mn in _BR1:
        return (_BR1[mn] << 26) | (parse_reg(args[0]) << 21) | _branch_off(args[1], pc, syms)
    if mn in _REGIMM:
        return (0x01 << 26) | (parse_reg(args[0]) << 21) | (_REGIMM[mn] << 16) | _branch_off(args[1], pc, syms)
    if mn == "lui":
        return (0x0F << 26) | (parse_reg(args[0]) << 16) | (_eval_imm(args[1], syms) & 0xFFFF)
    if mn in _I_ALU:
        return (_I_ALU[mn] << 26) | (parse_reg(args[1]) << 21) | (parse_reg(args[0]) << 16) | (_eval_imm(args[2], syms) & 0xFFFF)
    if mn in _I_MEM:
        m = _MEM_OP_RE.match(args[1])
        if not m:
            raise ValueError(f"Expected off(base) for {mn}: {arg_str!r}")
        off = _eval_imm(m.group(1), syms) & 0xFFFF
        return (_I_MEM[mn] << 26) | (parse_reg(m.group(2)) << 21) | (parse_reg(args[0]) << 16) | off
    if mn in _COP0_RS:
        return (0x10 << 26) | (_COP0_RS[mn] << 21) | (parse_reg(args[0]) << 16) | (parse_reg(args[1], COP0_MAP) << 11)
    if mn in _COP2_RS:
        return (0x12 << 26) | (_COP2_RS[mn] << 21) | (parse_reg(args[0]) << 16) | (parse_reg(args[1]) << 11)
    if mn in _GTE_FIXED:
        return _GTE_FIXED[mn]
    if mn in _GTE_SF:
        sf = (_eval_imm(args[0], syms) & 1) if args else 0
        return _GTE_SF[mn] | (sf << 19)
    if mn == "mvmva":
        vals = [_eval_imm(a, syms) for a in args]
        sf, mx, v, cv, lm = vals[0] & 1, vals[1] & 3, vals[2] & 3, vals[3] & 3, vals[4] & 1
        return 0x4A400012 | (sf << 19) | (mx << 17) | (v << 15) | (cv << 13) | (lm << 10)
    if mn == "cop2":
        return (0x12 << 26) | (1 << 25) | (_eval_imm(args[0], syms) & 0x01FFFFFF)
    raise ValueError(f"Unsupported mnemonic: {op!r} ({arg_str!r})")


def decode_word(word: int) -> tuple[str, str]:
    """Decode a 32-bit R3000A/COP0/COP2 word into (mnemonic, category) for round-trip checks."""
    if word == 0:
        return "nop", "Nop"
    op, rs, rt, funct = (word >> 26) & 0x3F, (word >> 21) & 0x1F, (word >> 16) & 0x1F, word & 0x3F
    if op == 0x00:
        rev = {**{v: (k, "AluR") for k, v in _R_ALU3.items()}, **{v: (k, "AluR") for k, v in _R_SHIFTV.items()},
               **{v: (k, "ShiftImm") for k, v in _R_SHIFT.items()}, **{v: (k, "HiLo") for k, v in _R_HILO_RD.items()},
               **{v: (k, "HiLo") for k, v in _R_HILO_RS.items()}, **{v: (k, "HiLo") for k, v in _R_MULDIV.items()},
               0x08: ("jr", "JumpReg"), 0x09: ("jalr", "JumpReg"), 0x0C: ("syscall", "Syscall"), 0x0D: ("break", "Break")}
        return rev.get(funct, (".word", "DataWord"))
    if op == 0x01:
        return ({v: (k, "RegimmBranch") for k, v in _REGIMM.items()}).get(rt, (".word", "DataWord"))
    if op in (0x02, 0x03):
        return ("j" if op == 0x02 else "jal"), "JumpImm"
    if op in (0x04, 0x05, 0x06, 0x07):
        return {0x04: "beq", 0x05: "bne", 0x06: "blez", 0x07: "bgtz"}[op], "BranchImm"
    if op == 0x0F:
        return "lui", "AluImm"
    if op in _I_ALU.values():
        return next(k for k, v in _I_ALU.items() if v == op), "AluImm"
    if op in _I_MEM.values():
        mn = next(k for k, v in _I_MEM.items() if v == op)
        return mn, ("Cop2LoadStore" if op in (0x32, 0x3A) else "LoadStore")
    if op == 0x10:
        if word == 0x42000010:
            return "rfe", "Cop0"
        return {v: (k, "Cop0") for k, v in _COP0_RS.items()}.get(rs, (".word", "DataWord"))
    if op == 0x12:
        if (word & (1 << 25)) != 0:
            return {0x01: "rtps", 0x06: "nclip", 0x0C: "op", 0x12: "mvmva", 0x28: "sqr", 0x2D: "avsz3", 0x2E: "avsz4", 0x30: "rtpt", 0x3D: "gpf", 0x3E: "gpl"}.get(funct, "cop2"), "Cop2Command"
        return {v: (k, "Cop2Transfer") for k, v in _COP2_RS.items()}.get(rs, (".word", "DataWord"))
    return ".word", "DataWord"
