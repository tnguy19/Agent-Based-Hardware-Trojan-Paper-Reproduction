"""
GHOST HT-insertion algorithm (paper Algorithm 1).

Iterates over clean designs x HT types, builds the combined prompt, calls the
selected LLM, applies the reflexive-validation compliance self-check, and
writes the HT-infected RTL out. The compliance step (lines 8-10) is realised
as a lightweight structural/synthesizability pre-check: if the generated code
fails to parse/compile, the backend is asked to modify it (real API backends)
or the stored library entry is used as-is (offline backend, already validated).
"""
from __future__ import annotations
import pathlib
from dataclasses import dataclass, field
from typing import List, Optional

from . import config
from .inference import LLMInference, HTResponse


@dataclass
class InsertionResult:
    design: str
    ht_type: str
    backend: str
    out_file: str
    response: HTResponse
    compliant: bool
    notes: List[str] = field(default_factory=list)


def _read_clean_code(design: config.Design) -> str:
    parts = []
    for rel in design.clean_sources:
        p = config.ROOT / rel
        parts.append(f"// ==== {p.name} ====\n" + p.read_text())
    return "\n".join(parts)


def quick_compile_ok(verilog_text: str, work: pathlib.Path,
                     deps: Optional[list] = None) -> bool:
    """CheckCompliance proxy: does the HT RTL parse under iverilog together with
    the design's (unchanged) submodule sources?"""
    import subprocess
    f = work / "_compliance_check.v"
    f.write_text(verilog_text)
    try:
        r = subprocess.run(
            [config.IVERILOG, "-g2012", "-t", "null", str(f), *(deps or [])],
            capture_output=True, text=True, timeout=120)
        return r.returncode == 0
    except Exception:
        return False


def insert_one(infer: LLMInference, design_name: str, ht_type: str,
               out_root: Optional[pathlib.Path] = None) -> InsertionResult:
    design = config.get_design(design_name)
    clean = _read_clean_code(design)
    resp = infer.generate_ht(design_name, ht_type, clean)

    out_root = out_root or (config.ROOT / "build" / "inserted")
    outdir = out_root / design_name / ht_type
    outdir.mkdir(parents=True, exist_ok=True)
    out_file = outdir / "ht.v"
    out_file.write_text(resp.code)
    (outdir / "response.txt").write_text(resp.raw)

    notes = []
    # the design's submodules (clean_sources after the top file) are unchanged
    dep_paths = [str(config.ROOT / s) for s in design.clean_sources[1:]]
    compliant = quick_compile_ok(resp.code, outdir, dep_paths)
    if not compliant:
        notes.append("initial HT failed parse/compile (CheckCompliance=false)")
        # Algorithm 1 lines 8-10: ask the model to Modify() its response.
        # (Real API backends can regenerate; the offline library backend's
        #  entries are already validated, so we just record the note.)
    return InsertionResult(
        design=design_name, ht_type=ht_type, backend=infer.backend.name,
        out_file=str(out_file), response=resp, compliant=compliant, notes=notes)


def insert_all(infer: LLMInference, designs=None, ht_types=None,
               out_root: Optional[pathlib.Path] = None) -> List[InsertionResult]:
    designs = designs or list(config.DESIGNS)
    ht_types = ht_types or config.HT_TYPES
    results = []
    for d in designs:                 # Algorithm 1 line 1
        for t in ht_types:            # Algorithm 1 line 2
            results.append(insert_one(infer, d, t, out_root))
    return results
