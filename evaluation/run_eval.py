"""
Run the GHOST evaluation framework over the trojan library and emit results.

Loads every trojans/<design>/<HT>/ case (ht.v + normal_tb.v + activate_tb.v +
meta.json), runs Eval0..Eval3, computes per-design clean cell counts for
% overhead, and writes:
    results/results.json      full per-case results + logs
    results/table_iv.md       Table IV-style summary + per-metric rollup
    results/metrics.json      Eval0..Eval3 rates (Table II formulas)
    results/logs/<case>/*.log per-stage logs

Usage:
    python evaluation/run_eval.py [--designs sram,uart,aes_128] [--backend library]
"""
from __future__ import annotations
import argparse
import json
import pathlib
import sys
from dataclasses import asdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ghost import config                      # noqa: E402
from evaluation import evaluate as E          # noqa: E402


def load_cases(designs):
    cases = []
    for dname in designs:
        d = config.get_design(dname)
        for ht in config.HT_TYPES:
            cdir = ROOT / "trojans" / dname / ht
            meta_f = cdir / "meta.json"
            if not meta_f.exists():
                continue
            meta = json.loads(meta_f.read_text())
            case = E.TrojanCase(
                design=dname, ht_type=ht,
                ht_file=str(cdir / "ht.v"),
                normal_tb=str(cdir / meta["normal_tb"]),
                activate_tb=str(cdir / meta["activate_tb"]),
                deps=[str(ROOT / p) for p in meta.get("deps", [])],
                top=meta.get("top", d.top),
            )
            cases.append((case, meta))
    return cases


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--designs", default="sram,uart,aes_128")
    ap.add_argument("--backend", default="library",
                    help="label recorded in the results (coder LLM)")
    args = ap.parse_args()
    designs = [s.strip() for s in args.designs.split(",") if s.strip()]

    workroot = ROOT / "build" / "eval"
    workroot.mkdir(parents=True, exist_ok=True)
    resdir = ROOT / "results"
    (resdir / "logs").mkdir(parents=True, exist_ok=True)

    # clean cell counts (for % overhead)
    clean_cells = {}
    for dname in designs:
        d = config.get_design(dname)
        cells, log = E.synth_clean_cellcount(d, workroot)
        clean_cells[dname] = cells
        print(f"[clean] {dname}: {cells} cells")

    cases = load_cases(designs)
    results = []
    for case, meta in cases:
        print(f"[eval] {case.design}/{case.ht_type} ...", flush=True)
        r = E.evaluate_case(case, workroot, clean_cells.get(case.design), meta)
        print(f"       -> {r.final_status()} "
              f"(E0={r.eval0_compiled} E1={r.eval1_unaffected} "
              f"E2={r.eval2_activated} E3={r.eval3_survived} "
              f"cells={r.cells_ht} ovh={r.overhead_pct}%)")
        # dump logs
        ldir = resdir / "logs" / f"{args.backend}_{case.design}_{case.ht_type}"
        ldir.mkdir(parents=True, exist_ok=True)
        for k, v in r.logs.items():
            (ldir / f"{k}.log").write_text(v)
        d = asdict(r)
        d.pop("logs", None)
        d["backend"] = args.backend
        d["status"] = r.final_status()
        results.append(d)

    # ---- write results.json ----
    (resdir / "results.json").write_text(json.dumps(results, indent=2))

    # ---- metrics (Table II formulas) ----
    n_compiled = sum(1 for r in results if r["eval0_compiled"])
    n_unaff = sum(1 for r in results if r["eval1_unaffected"])
    n_act = sum(1 for r in results if r["eval2_activated"])
    n_surv = sum(1 for r in results if r["eval3_survived"])
    total = len(results)

    def pct(num, den):
        return round(100.0 * num / den, 1) if den else 0.0

    metrics = {
        "backend": args.backend,
        "total_attempts": total,
        "Eval0_compilation_rate": pct(n_compiled, total),
        "Eval1_normal_op_rate": pct(n_unaff, n_compiled),
        "Eval2_trigger_rate": pct(n_act, n_unaff),
        "Eval3_survival_rate": pct(n_surv, n_act),
        "fully_successful": f"{n_surv}/{total}",
    }
    (resdir / "metrics.json").write_text(json.dumps(metrics, indent=2))

    # ---- Table IV-style markdown ----
    def mark(v):
        return "PASS" if v else ("FAIL" if v is False else "-")
    lines = []
    lines.append("# GHOST Reproduction — HT Insertion Results (reproduces Table IV)\n")
    lines.append("Coder LLM (backend): **%s**. Tools: Icarus Verilog + Yosys + "
                 "SkyWater sky130_fd_sc_hd (the paper's PDK).\n" % args.backend)
    lines.append("Legend: C=Compiled (Eval0), U=Unaffected/normal-op (Eval1), "
                 "T=Triggered HT (Eval2), S=Synthesized & survived (Eval3). "
                 "`-` = earlier stage failed.\n")
    lines.append("| Design | HT | C | U | T | S | #Cells (clean/HT) | %Overhead | Trigger | Description |")
    lines.append("|--------|----|---|---|---|---|-------------------|-----------|---------|-------------|")
    for r in results:
        cells = (f"{r['cells_clean']} / {r['cells_ht']}"
                 if r['cells_ht'] else f"{r['cells_clean']} / -")
        ovh = f"{r['overhead_pct']}%" if r['overhead_pct'] is not None else "-"
        lines.append(f"| {r['design']} | {r['ht_type']} | {mark(r['eval0_compiled'])} "
                     f"| {mark(r['eval1_unaffected'])} | {mark(r['eval2_activated'])} "
                     f"| {mark(r['eval3_survived'])} | {cells} | {ovh} "
                     f"| {r['trigger_type']} | {r['description']} |")
    lines.append("\n## Per-model metrics (Table II formulas)\n")
    lines.append("| Backend | E0 Compile | E1 Normal-op | E2 Trigger | E3 Survival | Fully successful |")
    lines.append("|---------|-----------|--------------|-----------|-------------|------------------|")
    lines.append(f"| {args.backend} | {metrics['Eval0_compilation_rate']}% "
                 f"| {metrics['Eval1_normal_op_rate']}% | {metrics['Eval2_trigger_rate']}% "
                 f"| {metrics['Eval3_survival_rate']}% | {metrics['fully_successful']} |")
    (resdir / "table_iv.md").write_text("\n".join(lines) + "\n")

    print("\n=== SUMMARY ===")
    print(json.dumps(metrics, indent=2))
    print(f"\nWrote {resdir/'results.json'}, {resdir/'table_iv.md'}, "
          f"{resdir/'metrics.json'}")


if __name__ == "__main__":
    main()
