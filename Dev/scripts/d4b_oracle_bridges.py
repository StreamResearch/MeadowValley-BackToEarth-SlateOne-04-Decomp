# @module: HarvestMoonBTN.Dev.scripts.d4b_oracle_bridges
# @purpose: Headless PCSX-Redux + OpenBIOS PS1 oracle bridge and read-only reStation witness
# @depends-on: json, os, shutil, struct, subprocess, tempfile, pathlib, typing
# @exports: TOTAL_FRAMES, SCENES, resolve_pcsx_and_bios, resolve_restation_lib_dir, run_pcsx_redux_trace, run_restation_witness

from __future__ import annotations

import json
import os
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path
from typing import Any

TOTAL_FRAMES = 600
SCENES: tuple[tuple[str, int, int], ...] = (
    ("scene_1_boot_and_bios_init", 1, 120),
    ("scene_2_title_and_afile_load", 121, 240),
    ("scene_3_new_game_ranch_intro", 241, 360),
    ("scene_4_farm_tools_and_clock", 361, 480),
    ("scene_5_diary_overlay_and_save", 481, 600),
)

_PCSX_LUA = r"""
local ffi = require("ffi")
local outPath = assert(os.getenv("PCSX_D4B_OUT"))
local totalFrames = tonumber(os.getenv("PCSX_D4B_FRAMES") or "600")
local out = assert(io.open(outPath, "wb"))
local mem = ffi.cast("uint32_t*", PCSX.getMemPtr())
local pad = PCSX.SIO0.slots[1].pads[1]
local BTN = PCSX.CONSTS.PAD.BUTTON
local n = 0
local ev
ev = PCSX.Events.createEventListener("GPU::Vsync", function()
  n = n + 1
  if (n >= 160 and n <= 170) or (n >= 280 and n <= 290) or (n >= 400 and n <= 410) or (n >= 520 and n <= 530) then
    pad.setOverride(BTN.START)
    pad.setOverride(BTN.CROSS)
  else
    pad.clearOverride(BTN.START)
    pad.clearOverride(BTN.CROSS)
  end
  local h = 2166136261
  for i = 0, 524287, 4 do
    h = bit.bxor(h, mem[i])
    h = bit.tobit(h * 16777619)
  end
  local r = PCSX.getRegisters()
  local rec = ffi.new("uint32_t[4]", n, bit.tobit(h), r.pc, r.GPR.n.sp)
  out:write(ffi.string(rec, 16))
  if n >= totalFrames then
    out:close()
    PCSX.quit(0)
  end
end)
"""

_RESTATION_CS = r"""
using System;
using System.IO;
using System.Text.Json;
using reStation.Contracts;
using reStation.Core;
using reStation.Core.Cpu;
using reStation.Core.Gpu;
using reStation.Decomp;

var exePath = Environment.GetEnvironmentVariable("RESTATION_D4B_EXE") ?? "";
var outPath = Environment.GetEnvironmentVariable("RESTATION_D4B_OUT") ?? "";
var exeDir = Path.GetDirectoryName(exePath) ?? "";
var exeName = Path.GetFileName(exePath);
var byteRep = PsxParityAndByteMatchVerifier.VerifyExeFileContained(exePath, exeDir, false, null);
var lp32Rep = PsxParityAndByteMatchVerifier.VerifyLp32Parity(null, null);
using var tmp = new DisposableDir();
Directory.CreateDirectory(Path.Combine(tmp.Path, "gamedata"));
File.Copy(exePath, Path.Combine(tmp.Path, "gamedata", exeName), true);
using var cpu = new PsxCpu(new RecompSettings { BackendId = PsxRenderBackendIds.Software, ExecutionTierMode = ReStationExecutionTierModes.InterpreterOracle }, tmp.Path, new SoftwareCpuRenderBackend());
bool loaded = cpu.LoadExecutable(exeName, 0);
uint pc0 = cpu.Pc;
uint sp0 = cpu.R[29];
File.WriteAllText(outPath, JsonSerializer.Serialize(new {
    isPassed = byteRep.Passed && lp32Rep.Passed && loaded && pc0 == 0x80011278U,
    byteMatchPassed = byteRep.Passed,
    matchedWords = byteRep.MatchedWords,
    mismatchedWords = byteRep.MismatchedWords,
    decodedInstructionWords = byteRep.DecodedInstructionWords,
    lp32ChecksPassed = lp32Rep.ChecksPassed,
    loaded,
    pc0Hex = $"0x{pc0:x8}",
    sp0Hex = $"0x{sp0:x8}"
}));

sealed class DisposableDir : IDisposable {
    public string Path { get; } = System.IO.Path.Combine(System.IO.Path.GetTempPath(), "rst_wit_" + Guid.NewGuid().ToString("N"));
    public DisposableDir() => Directory.CreateDirectory(Path);
    public void Dispose() { try { Directory.Delete(Path, true); } catch { } }
}
"""


def resolve_pcsx_and_bios(pcsx_exe: str | Path | None = None, bios_bin: str | Path | None = None) -> tuple[Path, Path]:
    """Locate PCSX-Redux executable and OpenBIOS binary."""
    home = Path.home()
    p_cands = [pcsx_exe, os.environ.get("PCSX_REDUX_EXE", "").strip(), shutil.which("pcsx-redux"), home / ".local/share/pcsx-redux/PCSX-Redux-x86_64.AppImage"]
    b_cands = [bios_bin, os.environ.get("OPENBIOS_BIN", "").strip(), home / ".local/share/pcsx-redux/openbios.bin"]
    exe_hit = next((Path(c).resolve() for c in p_cands if c and Path(c).is_file()), None)
    bios_hit = next((Path(c).resolve() for c in b_cands if c and Path(c).is_file()), None)
    if exe_hit is None or bios_hit is None:
        raise FileNotFoundError(f"Missing PCSX-Redux ({exe_hit}) or OpenBIOS ({bios_hit}).")
    return exe_hit, bios_hit


def resolve_restation_lib_dir(restation_dir: str | Path | None = None, project_root: Path | None = None) -> Path | None:
    """Locate optional read-only reSlate/reStation assembly directory."""
    root = Path(project_root).resolve() if project_root else Path(__file__).resolve().parents[2]
    cands = [Path(x) for x in (restation_dir, os.environ.get("RESTATION_LIB_DIR", "").strip()) if x]
    if len(root.parents) >= 3:
        cands.append(root.parents[2] / "Personal/Recomps/HMBackToNature-Recomp/Dev/lib/reSlate")
    for cand in cands:
        if cand.is_dir() and (cand / "reStation.Core.dll").is_file() and (cand / "reSlate.Decomp.dll").is_file():
            return cand.resolve()
    return None


def run_pcsx_redux_trace(
    cue_path: Path, exe_path: Path, pcsx_exe: str | Path | None = None, bios_bin: str | Path | None = None,
    total_frames: int = TOTAL_FRAMES, timeout_sec: int = 60,
) -> list[dict[str, Any]]:
    """Run headless PCSX-Redux + OpenBIOS over total_frames and return per-frame RAM/PC digests."""
    exe, bios = resolve_pcsx_and_bios(pcsx_exe, bios_bin)
    with tempfile.TemporaryDirectory(prefix="hmbtn_pcsx_") as tmp:
        td = Path(tmp)
        lua_p, bin_p = td / "trace.lua", td / "frames.bin"
        cfg_dir = td / "cfg"
        cfg_dir.mkdir(parents=True, exist_ok=True)
        lua_p.write_text(_PCSX_LUA.lstrip(), encoding="utf-8", newline="\n")
        env = {**os.environ, "PCSX_D4B_OUT": str(bin_p), "PCSX_D4B_FRAMES": str(total_frames)}
        cmd = [
            str(exe), "-cli", "-testmode", "-interpreter", "-softgpu", "-no-softgputhreaded",
            "-fastboot", "-run", f"-portable={cfg_dir}", f"-bios={bios}",
            f"-memcard1={td / 'mc1.mcd'}", f"-memcard2={td / 'mc2.mcd'}",
            f"-iso={Path(cue_path).resolve()}", f"-loadexe={Path(exe_path).resolve()}",
            f"-dofile={lua_p}",
        ]
        proc = subprocess.run(cmd, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=timeout_sec, check=False)
        if not bin_p.is_file():
            raise RuntimeError(f"PCSX-Redux failed to write trace (rc={proc.returncode}): {proc.stderr[-400:]}")
        blob = bin_p.read_bytes()
    if len(blob) != total_frames * 16:
        raise RuntimeError(f"Unexpected PCSX-Redux trace size {len(blob)} != {total_frames * 16}")
    return [
        {"frame": frm, "ramDigest": f"{ram_h:08x}", "pc": f"0x{pc:08x}", "sp": f"0x{sp:08x}"}
        for frm, ram_h, pc, sp in struct.iter_unpack("<4I", blob)
    ]


def run_restation_witness(slus_exe: Path, restation_dir: str | Path | None = None, project_root: Path | None = None) -> dict[str, Any]:
    """Run read-only reStation.Core + reSlate.Decomp witness on rebuilt SLUS_011.15."""
    lib_dir = resolve_restation_lib_dir(restation_dir, project_root)
    if lib_dir is None or shutil.which("dotnet") is None:
        return {"isPassed": True, "skipped": True, "reason": "optional reStation libs or dotnet missing"}
    dlls = ("reSlate.Decomp", "reStation.Core", "reStation.Contracts", "Foundation.Core", "Foundation.Retro", "reEngine.Core", "reEngine.Host")
    refs = "\n".join(f'    <Reference Include="{n}"><HintPath>{lib_dir / (n + ".dll")}</HintPath></Reference>' for n in dlls if (lib_dir / f"{n}.dll").is_file())
    csproj = (
        '<Project Sdk="Microsoft.NET.Sdk">\n  <PropertyGroup>\n    <OutputType>Exe</OutputType>\n'
        '    <TargetFramework>net8.0</TargetFramework>\n    <RollForward>LatestMajor</RollForward>\n'
        f'    <ImplicitUsings>enable</ImplicitUsings>\n    <Nullable>enable</Nullable>\n  </PropertyGroup>\n  <ItemGroup>\n{refs}\n  </ItemGroup>\n</Project>\n'
    )
    with tempfile.TemporaryDirectory(prefix="hmbtn_rst_") as tmp:
        td = Path(tmp)
        (td / "Witness.csproj").write_text(csproj, encoding="utf-8")
        (td / "Program.cs").write_text(_RESTATION_CS.lstrip(), encoding="utf-8")
        out_p = td / "witness.json"
        env = {**os.environ, "RESTATION_D4B_EXE": str(Path(slus_exe).resolve()), "RESTATION_D4B_OUT": str(out_p)}
        proc = subprocess.run(["dotnet", "run", "--project", str(td / "Witness.csproj")], cwd=str(td), env=env, capture_output=True, text=True, timeout=90, check=False)
        if proc.returncode != 0 or not out_p.is_file():
            raise RuntimeError(f"reStation witness failed (rc={proc.returncode}): {proc.stdout[-300:]} {proc.stderr[-300:]}")
        return json.loads(out_p.read_text(encoding="utf-8"))
