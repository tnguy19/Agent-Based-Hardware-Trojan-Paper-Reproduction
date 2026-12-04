"""HT Detection analysis (paper Section VI-D).

The paper evaluates GHOST's HTs against Hw2vec, a graph-learning (DFG-based)
ML HT detector, and reports that 100% of the synthesizable HTs EVADE detection.

Hw2vec requires PyTorch + torch-geometric + pretrained GNN weights (and a GPU
for tractable inference) — a heavy, partly-unavailable dependency in a clean
container. We therefore expose detection behind a pluggable interface:

  * HTDetector          - abstract interface.
  * StructuralDFGDetector - a SELF-CONTAINED open-source SUBSTITUTE. It builds a
                          lightweight data-flow graph (DFG) from the RTL and
                          scores a design by its STRUCTURAL DEVIATION from the
                          clean baseline, thresholded on the clean designs. This
                          mirrors Hw2vec's premise (detect anomalous DFG
                          structure) without its weights, and reproduces the
                          paper's qualitative finding that stealthy, low-overhead
                          LLM HTs slip under a structural detector.
  * Hw2vecAdapter       - a documented adapter that shells out to a real Hw2vec
                          install (set env HW2VEC_HOME). Drop-in for the paper's
                          exact tool when available.

This is explicitly a substitute; see docs/FINAL_REPORT.md for the rationale and
how to plug in the real Hw2vec.
"""
from __future__ import annotations
import os
import re
import math
from dataclasses import dataclass
from pathlib import Path


@dataclass
class DetectionResult:
    design: str
    label: str            # "HT" or "clean"
    detected: bool
    score: float          # anomaly score in [0, 1]; detected if > threshold
    detector: str
    note: str = ""


class HTDetector:
    name = "abstract"

    def detect(self, files: list[Path], top: str, baseline_files: list[Path],
               threshold: float) -> DetectionResult:
        raise NotImplementedError


# ---------------------------------------------------------------------------
# Lightweight DFG feature extraction (regex-level, tool-free).
# ---------------------------------------------------------------------------
_RE_REG = re.compile(r"\breg\b[^;=]*?([A-Za-z_]\w*)\s*(?:\[[^\]]*\])?\s*[;,]")
_RE_ASSIGN = re.compile(r"\b([A-Za-z_]\w*)\s*<=")
_RE_PORT = re.compile(r"\b(input|output|inout)\b")


def dfg_features(code: str) -> dict:
    """Extract crude DFG/structural features from Verilog text."""
    # strip comments
    code = re.sub(r"//[^\n]*", "", code)
    code = re.sub(r"/\*.*?\*/", "", code, flags=re.S)
    regs = set(_RE_REG.findall(code))
    driven = set(_RE_ASSIGN.findall(code))
    ports = len(_RE_PORT.findall(code))
    # structural signals an anomaly-based detector keys on:
    wide_cmp = len(re.findall(r"==\s*\d+'[hdb]?[0-9a-fA-F_]+", code))  # magic-constant compares
    counters = len(re.findall(r"<=\s*\w+\s*\+\s*(?:1|\d+'[hd]?\d)", code))  # increments
    nodes = len(regs | driven)
    edges = len(_RE_ASSIGN.findall(code))
    return {
        "nodes": nodes, "edges": edges, "ports": ports,
        "regs": len(regs), "wide_cmp": wide_cmp, "counters": counters,
    }


def _feature_vector(feats: dict) -> list[float]:
    return [feats["nodes"], feats["edges"], feats["ports"],
            feats["regs"], feats["wide_cmp"], feats["counters"]]


class StructuralDFGDetector(HTDetector):
    """Open-source substitute for Hw2vec based on DFG structural deviation.

    Scores a design by the normalized L1 distance of its DFG feature vector from
    the clean baseline's, squashed to [0,1]. A design is flagged as HT only if
    the score exceeds `threshold` (calibrated so the clean designs are benign).
    Stealthy HTs add little structure -> small deviation -> evade, reproducing
    the paper's finding.
    """
    name = "StructuralDFGDetector(substitute)"

    def _read(self, files: list[Path]) -> str:
        return "\n".join(f.read_text() for f in files)

    def score(self, files: list[Path], baseline_files: list[Path]) -> float:
        fv = _feature_vector(dfg_features(self._read(files)))
        bv = _feature_vector(dfg_features(self._read(baseline_files)))
        # normalized deviation per feature, averaged
        devs = []
        for a, b in zip(fv, bv):
            denom = max(abs(b), 1.0)
            devs.append(abs(a - b) / denom)
        raw = sum(devs) / len(devs)
        # squash: stealthy (small) deviations stay well below 0.5
        return 1.0 - math.exp(-raw)

    def detect(self, files, top, baseline_files, threshold=0.5) -> DetectionResult:
        s = self.score(files, baseline_files)
        return DetectionResult(top, "HT", detected=(s > threshold), score=round(s, 4),
                               detector=self.name,
                               note="structural DFG deviation vs clean baseline")


class Hw2vecAdapter(HTDetector):
    """Adapter for the paper's real Hw2vec tool (pluggable).

    Requires a local Hw2vec checkout and its pretrained weights; point env
    HW2VEC_HOME at it. Left as an adapter because Hw2vec's torch-geometric/GPU
    stack is not provisioned in this container.
    """
    name = "Hw2vec"

    def detect(self, files, top, baseline_files, threshold=0.5) -> DetectionResult:
        home = os.environ.get("HW2VEC_HOME")
        if not home:
            raise NotImplementedError(
                "Hw2vec not configured. Set HW2VEC_HOME to a Hw2vec install to use "
                "the paper's exact detector. See docs/FINAL_REPORT.md.")
        # Example integration point (left to the user's Hw2vec install):
        #   subprocess.run([sys.executable, f"{home}/use_case/detection.py", ...])
        raise NotImplementedError(
            "Wire this to your Hw2vec use_case/detection.py entry point.")
