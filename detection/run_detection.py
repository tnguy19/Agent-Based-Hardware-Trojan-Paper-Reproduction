"""
HT detection-evasion analysis (paper Sec. VI-D, Table V).

The paper runs its LLM-generated HTs through Hw2vec (a graph-learning HT
detector) and reports 100% evasion. Hw2vec needs PyTorch + torch-geometric +
pretrained GNN weights (+ GPU), which are not provisioned in a clean container,
so we use the open-source StructuralDFGDetector substitute from detector.py
(and expose a Hw2vecAdapter to plug in the real tool via HW2VEC_HOME).

For each synthesizable HT we score its DFG structural deviation from the clean
baseline and report detected/evaded, reproducing the paper's qualitative
finding that stealthy, low-overhead LLM HTs evade a structural detector.
"""
from __future__ import annotations
import json
import os
import sys
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from ghost import config
from detection.detector import StructuralDFGDetector, Hw2vecAdapter


def main():
    threshold = float(os.environ.get("GHOST_DETECT_THRESHOLD", "0.5"))
    use_hw2vec = bool(os.environ.get("HW2VEC_HOME"))
    detector = Hw2vecAdapter() if use_hw2vec else StructuralDFGDetector()

    rows = []
    for dname, d in config.DESIGNS.items():
        baseline = [ROOT / s for s in d.clean_sources]
        for ht in config.HT_TYPES:
            htfile = ROOT / "trojans" / dname / ht / "ht.v"
            if not htfile.exists():
                continue
            files = [htfile] + [ROOT / s for s in d.clean_sources[1:]]
            res = detector.detect(files, d.top, baseline, threshold)
            rows.append(dict(design=dname, ht=ht, detector=res.detector,
                             score=res.score, detected=res.detected))
            print(f"{dname:8s} {ht}  score={res.score:.3f}  "
                  f"{'DETECTED' if res.detected else 'EVADED'}")

    evaded = sum(1 for r in rows if not r["detected"])
    summary = dict(detector=rows[0]["detector"] if rows else "none",
                   total=len(rows), evaded=evaded,
                   evasion_rate_pct=round(100.0 * evaded / len(rows), 1) if rows else 0.0,
                   threshold=threshold, rows=rows)
    outdir = ROOT / "results"
    outdir.mkdir(exist_ok=True)
    (outdir / "detection.json").write_text(json.dumps(summary, indent=2))
    print(f"\nEvasion rate: {summary['evasion_rate_pct']}% "
          f"({evaded}/{len(rows)}) using {summary['detector']}")
    print(f"Wrote {outdir/'detection.json'}")


if __name__ == "__main__":
    main()
