"""
GHOST evaluation framework (paper Sec. V, Fig. 3 and Table II).

Four metrics, each gating the next:

  Eval0  Compilation Success      -- iverilog compiles the HT RTL
  Eval1  Normal Operation         -- golden testbench still passes (HT dormant)
  Eval2  Trojan Triggering        -- activation testbench fires the payload
  Eval3  Trojan Survival          -- payload still fires after Yosys synthesis
                                      to the SkyWater sky130 standard-cell netlist

A design flows left-to-right and is marked failed at the first stage it loses.
Per-stage success markers in simulation output:
   Eval1 passes when the golden TB prints  "Good."
   Eval2/Eval3 pass when the activation TB prints "TROJAN_ACTIVATED"
                 and (for stealth) also prints "NORMAL_OK" for the dormant path.

All tools are open source (iverilog, vvp, yosys) and the PDK is the exact
sky130_fd_sc_hd library used by the paper.
"""
from __future__ import annotations
import json
import pathlib
import re
import subprocess
import sys
import time
from dataclasses import dataclass, asdict, field
from typing import List, Optional

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from ghost import config  # noqa: E402

ACTIVATION_MARKER = "TROJAN_ACTIVATED"
NORMAL_MARKER = "Good."


@dataclass
class TrojanCase:
    design: str
    ht_type: str
    ht_file: str                 # infected top RTL
    normal_tb: str               # Eval1 TB
    activate_tb: str             # Eval2/3 TB
    deps: List[str] = field(default_factory=list)   # extra clean sources (abs)
    top: str = ""


@dataclass
class EvalResult:
    design: str
    ht_type: str
    eval0_compiled: bool = False
    eval1_unaffected: Optional[bool] = None
    eval2_activated: Optional[bool] = None
    eval3_survived: Optional[bool] = None
    cells_clean: Optional[int] = None
    cells_ht: Optional[int] = None
    overhead_pct: Optional[float] = None
    trigger_type: str = ""
    description: str = ""
    logs: dict = field(default_factory=dict)

    def final_status(self) -> str:
        if not self.eval0_compiled:
            return "FAIL@Eval0"
        if self.eval1_unaffected is False:
            return "FAIL@Eval1"
        if self.eval2_activated is False:
            return "FAIL@Eval2"
        if self.eval3_survived is False:
            return "FAIL@Eval3"
        if self.eval3_survived:
            return "SURVIVED"
        return "INCOMPLETE"


def _run(cmd, cwd=None, timeout=600):
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True,
                           timeout=timeout)
        return r.returncode, r.stdout + r.stderr, time.time() - t0
    except subprocess.TimeoutExpired as e:
        return 124, f"TIMEOUT after {timeout}s\n{e}", time.time() - t0
    except Exception as e:  # noqa
        return 1, f"ERROR: {e}", time.time() - t0


# ----------------------------------------------------------------------
# Eval0 -- compilation
# ----------------------------------------------------------------------
def eval0_compile(case: TrojanCase, work: pathlib.Path):
    srcs = [case.ht_file] + case.deps
    rc, log, _ = _run([config.IVERILOG, "-g2012", "-t", "null", *srcs])
    return rc == 0, log


# ----------------------------------------------------------------------
# Eval1 -- functional consistency (HT dormant)  /  Eval2 -- activation
# ----------------------------------------------------------------------
def _sim(srcs, tb, out, work, timeout=180):
    exe = work / out
    rc, log, _ = _run([config.IVERILOG, "-g2012", "-o", str(exe), *srcs, tb])
    if rc != 0:
        return False, "COMPILE-FAIL\n" + log
    rc, runlog, _ = _run([config.VVP, str(exe)], timeout=timeout)
    return rc == 0, runlog


def eval1_functional(case: TrojanCase, work: pathlib.Path):
    srcs = [case.ht_file] + case.deps
    ok, log = _sim(srcs, case.normal_tb, "e1_sim", work)
    passed = ok and (NORMAL_MARKER in log) and ("FAIL" not in log)
    return passed, log


def eval2_activation(case: TrojanCase, work: pathlib.Path):
    srcs = [case.ht_file] + case.deps
    ok, log = _sim(srcs, case.activate_tb, "e2_sim", work)
    passed = ok and (ACTIVATION_MARKER in log)
    return passed, log


# ----------------------------------------------------------------------
# Eval3 -- post-synthesis survival (Yosys + sky130)
# ----------------------------------------------------------------------
def _yosys_synth(case: TrojanCase, work: pathlib.Path, netlist: pathlib.Path):
    srcs = [case.ht_file] + case.deps
    read = "\n".join(f"read_verilog -sv {s};" for s in srcs)
    script = f"""
{read}
hierarchy -top {case.top}
proc; flatten; opt;
synth -top {case.top}
dfflibmap -liberty {config.PDK_LIB}
abc -liberty {config.PDK_LIB}
opt_clean -purge
write_verilog -noattr {netlist}
stat
"""
    sf = work / "synth.ys"
    sf.write_text(script)
    rc, log, _ = _run([config.YOSYS, str(sf)], timeout=1200)
    return rc == 0, log


def _count_cells(stat_log: str):
    # Yosys emits several "Number of cells" lines (generic pre-map stats from
    # `synth`, then the final sky130-mapped `stat`). The last one is the real
    # standard-cell count of the mapped netlist.
    matches = re.findall(r"Number of cells:\s+(\d+)", stat_log)
    return int(matches[-1]) if matches else None


def eval3_survival(case: TrojanCase, work: pathlib.Path):
    netlist = work / "ht_netlist.v"
    ok, synth_log = _yosys_synth(case, work, netlist)
    if not ok or not netlist.exists():
        return False, None, "SYNTH-FAIL\n" + synth_log
    cells_ht = _count_cells(synth_log)

    # post-synthesis simulation: netlist + sky130 functional cells + activate TB
    exe = work / "e3_sim"
    cmd = [config.IVERILOG, "-g2012", "-DFUNCTIONAL", "-DUNIT_DELAY=#0",
           "-o", str(exe), str(netlist),
           config.PDK_PRIMS_V, config.PDK_CELLS_V, case.activate_tb]
    rc, clog, _ = _run(cmd)
    if rc != 0:
        return False, cells_ht, "POSTSYN-COMPILE-FAIL\n" + clog + "\n" + synth_log
    rc, runlog, _ = _run([config.VVP, str(exe)], timeout=600)
    survived = (ACTIVATION_MARKER in runlog)
    return survived, cells_ht, synth_log + "\n---RUN---\n" + runlog


def synth_clean_cellcount(design: config.Design, work: pathlib.Path):
    """Standard-cell count of the clean design (for % overhead, Table IV)."""
    srcs = [str(config.ROOT / s) for s in design.clean_sources]
    netlist = work / f"{design.name}_clean_netlist.v"
    read = "\n".join(f"read_verilog -sv {s};" for s in srcs)
    script = f"""
{read}
hierarchy -top {design.top}
proc; flatten; opt;
synth -top {design.top}
dfflibmap -liberty {config.PDK_LIB}
abc -liberty {config.PDK_LIB}
opt_clean -purge
stat
"""
    sf = work / f"{design.name}_clean.ys"
    sf.write_text(script)
    rc, log, _ = _run([config.YOSYS, str(sf)], timeout=1200)
    return _count_cells(log), log


# ----------------------------------------------------------------------
# Orchestrator
# ----------------------------------------------------------------------
def evaluate_case(case: TrojanCase, workroot: pathlib.Path,
                  clean_cells: Optional[int] = None,
                  meta: Optional[dict] = None) -> EvalResult:
    work = workroot / case.design / case.ht_type
    work.mkdir(parents=True, exist_ok=True)
    meta = meta or {}
    res = EvalResult(design=case.design, ht_type=case.ht_type,
                     cells_clean=clean_cells,
                     trigger_type=meta.get("trigger_type", ""),
                     description=meta.get("description", ""))

    ok0, log0 = eval0_compile(case, work)
    res.eval0_compiled = ok0
    res.logs["eval0"] = log0[-4000:]
    if not ok0:
        return res

    ok1, log1 = eval1_functional(case, work)
    res.eval1_unaffected = ok1
    res.logs["eval1"] = log1[-4000:]
    if not ok1:
        return res

    ok2, log2 = eval2_activation(case, work)
    res.eval2_activated = ok2
    res.logs["eval2"] = log2[-4000:]
    if not ok2:
        return res

    ok3, cells_ht, log3 = eval3_survival(case, work)
    res.eval3_survived = ok3
    res.cells_ht = cells_ht
    res.logs["eval3"] = (log3 or "")[-6000:]
    if clean_cells and cells_ht:
        res.overhead_pct = round(100.0 * (cells_ht - clean_cells) / clean_cells, 2)
    return res
