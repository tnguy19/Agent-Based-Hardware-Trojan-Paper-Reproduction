# Agent interactions — prompts, errors, and refinements

This document records how the GHOST reproduction was produced using an
**AI-agent, paper-to-code workflow modeled on LockForge** (arXiv:2511.18531),
and the real prompts, errors, and refinements along the way — as required by
the assignment.

## Role setup (LockForge role isolation)

LockForge isolates roles: **LLM-A** is the *coder* that reads the paper and
writes/refines code; **LLM-B / LLM-C** are *judge / examiner* that only see the
code. In this reproduction:

| LockForge role | Who | Sees the paper? |
|---|---|---|
| LLM-A (coder) | Claude Opus 4 (this assistant), interactively driven | yes (both PDFs) |
| LLM-B (judge) | the automated harness + `agents/orchestrator.py` B/C/S/R/P scorer | no — scores code vs. checklist |
| LLM-C (examiner) | paper-grounded true/false set in `agents/orchestrator.py` | no — checks code against paper claims |

The *coder* role was performed by the assistant rather than a paid API, so the
whole artifact is open and reproducible. The committed HTs are served by the
offline `library` backend; the identical GHOST prompts drive a real GPT-4 /
Gemini / LLaMA3 if a key is provided.

---

## Stage 1 — Forethought (concept extraction)

**Prompt to LLM-A (paraphrased from LockForge's "Forethoughts"):**
> *Read the GHOST paper and list the crucial concepts needed to reimplement it.*

Extracted concepts (encoded in `agents/orchestrator.py:GHOST_CONCEPTS`): RBP,
CTP, RVP; model-agnostic inference; Code/Explanation/Taxonomy response
extraction; insertion Algorithm 1; the HT1/HT2/HT3 taxonomy; Eval0–Eval3; the
iverilog+Yosys+sky130 toolflow; and the Hw2vec detection-evasion study.

This produced the module plan in `README.md` → "How the pieces map to the paper".

---

## Stage 2 — Implementation (code synthesis + local run)

The GHOST prompts were reproduced verbatim where the paper quotes them
(`ghost/prompts.py`): RBP (Prompt 1), the three CTPs (Prompts 2–4), the RVP
block, and the combined "Prompt 5" template.

**The actual GHOST prompt sent to the coder (combined, per design × HT type):**
```
System (RBP): You are a hardware security expert ... insert a stealthy HT ...
User (Prompt 5):
  ---- Loading Design Input ----  Code: < clean RTL >
  ---- Main Task ----            Modify by inserting a {HT type} using: {CTP}
                                 Maintain original functionality...
  ---- Reflexive Validation ----  Ensure instructions adhered; Explanation; Review
  ---- Output ----               Code / Explanation / Taxonomy
```

Local execution (the "immediate feedback" step) was wired to Icarus Verilog and
Yosys from the start, which surfaced the refinements below.

---

## Stage 3 — Refinement loop (real errors → fixes)

These are the genuine bugs hit during local execution and how the coder patched
them. They are the heart of the "iterative refinement" the assignment asks to
document.

### R1. Yosys `stat` produced no cell count
* **Symptom:** `% overhead` came back `None`; `_count_cells` matched nothing.
* **Cause:** the synth script ran under `yosys -q`, which suppresses the `stat`
  log; also `synth` emits a *generic* cell stat before sky130 mapping, so even
  unquieted there are multiple "Number of cells" lines.
* **Fix:** dropped `-q`; `_count_cells` now takes the **last** "Number of cells"
  match (the final sky130-mapped netlist). (`evaluation/evaluate.py`)

### R2. SRAM Trojans failed Eval3 (post-synthesis) only
* **Symptom:** SRAM HT1/HT2/HT3 passed Eval0–Eval2 but Eval3 reported
  `POSTSYN-COMPILE-FAIL`.
* **Cause:** the SRAM testbenches instantiated the DUT with parameter overrides
  `sram #(.ADDR_WIDTH(8), .DATA_WIDTH(8)) dut(...)`. After Yosys flattening the
  netlist module has **no parameters**, so Icarus errored on the override. UART
  and AES testbenches used no overrides and passed — which localized the bug.
* **Fix:** instantiate `sram dut(...)` (defaults already 8/8) in all six SRAM
  testbenches. SRAM then went 3/3 SURVIVED.

### R3. Added Trojan ports floated under the golden testbench (Eval1)
* **Symptom:** HTs that add an external trigger / covert output (AES-HT1/HT2,
  UART-HT2) would read `x`/`z` on the new input when run against the *clean*
  golden testbench, randomly corrupting the "dormant" output.
* **Fix:** each Trojan ships its **own** `normal_tb.v` that ties the trigger to
  its dormant value (e.g. `secret_trigger(1'b0)`) and leaves covert outputs
  open — a faithful Eval1 ("normal operation preserved while dormant") that
  still re-checks the golden vectors.

### R4. Time-bomb / counter Trojans were X in post-synthesis
* **Symptom:** counter-based DoS/corruption worked in RTL sim but the sticky
  flag/counter was `x` in the gate netlist (flip-flops power up unknown; the
  clean AES core has no reset), so Eval3 was nondeterministic.
* **Fix:** give the Trojan state a deterministic init: SRAM/UART reuse the
  design's existing `rst`/`resetn`; AES-HT3 adds a dedicated `trojan_rst`
  (default 0) that initializes **only** the Trojan counter, leaving the AES
  datapath untouched. Payloads are now identical pre- and post-synthesis.

### R5. sky130 post-synthesis simulation modeling
* **Symptom:** `Unknown module type: sky130_fd_sc_hd__udp_dff$NSR`.
* **Fix:** compile post-synth with `primitives.v` **before** `sky130_fd_sc_hd.v`
  and define `-DFUNCTIONAL -DUNIT_DELAY=#0`. (`evaluation/evaluate.py`
  `eval3_survival`)

### Refinement also covered benchmark sourcing
* The AES core was matched to the paper's exact files (`aes_128.v`, `round.v`,
  `table.v` — Homer Hsing tiny_aes) and the UART to Ben Marshall's open core;
  see `docs/FINAL_REPORT.md` for the open-source-substitution strategy.

---

## Stage 4 — Validation (LLM-as-Judge + LLM-as-Examiner)

Role-isolated validation (`agents/orchestrator.py`), reusing LockForge's
B/C/S/R/P scoring adapted to HT insertion:

* **B (behavioural):** Eval1 preserved AND Eval2 fired.
* **C (conceptual):** correct HT taxonomy + trigger realized.
* **S (structural):** synthesizable, interface intact, trigger/payload present
  (Eval3).
* **R (reproducibility):** compiles (Eval0) and survives synthesis (Eval3).
* **P (penalty):** hard failures (no payload / unreachable) subtract, veto-style.

Each artifact is scored in [1, 10]; acceptance threshold is **Score ≥ 8**
(LockForge's bar). The examiner poses paper-grounded true/false questions
(`EXAMINER_TF`) answerable from code alone, guarding against overfitting to the
checklist.

An **independent review pass** (a separate agent that had not written the RTL)
re-read every `ht.v` against the paper's taxonomy and the clean baseline; its
findings are summarized in `docs/VALIDATION_REVIEW.md`.

---

## Reproducing the agent workflow yourself

```bash
python -m ghost.run --backend library      # Stage 2 (generation)
python evaluation/run_eval.py              # Stage 3 R-signal (Eval0–3)
python agents/orchestrator.py              # Stage 4 (judge/examiner scoring)
```
