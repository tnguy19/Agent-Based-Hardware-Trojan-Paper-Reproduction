# Final report — GHOST reproduction

**Paper reproduced:** *Unleashing GHOST: An LLM-Powered Framework for Automated
Hardware Trojan Design* (Faruque, Jamieson, Patooghy, Badawy; arXiv:2412.02816).
**Methodology followed:** *LockForge* multi-agent paper-to-code
(arXiv:2511.18531).

## 1. What GHOST is, and what we reproduced

GHOST drives an LLM to insert stealthy Hardware Trojans into RTL using three
prompting strategies (RBP/CTP/RVP), then measures the results with a four-stage
flow (Eval0 compile → Eval1 normal-op → Eval2 trigger → Eval3 post-synthesis
survival) and finally checks that an ML HT detector (Hw2vec) misses them.

We reproduced **all of it end-to-end**: the prompting + inference + insertion
framework (`ghost/`), the Eval0–Eval3 harness on a real toolflow
(`evaluation/`), nine HT-infected designs across three cores and three HT
taxonomies (`trojans/`), and a detection-evasion analysis (`detection/`). The
measured results are in `results/`.

## 2. Bottlenecks encountered and how we handled them

The assignment specifically asks to document proprietary/benchmark/PDK/data
bottlenecks and our replacement strategy. There were four.

### 2.1 Closed LLM APIs (GPT-4 / Gemini / Groq-LLaMA3)
* **Bottleneck:** the paper's coders are paid, closed models behind API keys
  and specific snapshots — not reproducible in an open artifact, and nondeterministic.
* **Strategy — decouple the model behind an interface.** `ghost/llm_backends.py`
  exposes one `generate()` API with four implementations: `OpenAIBackend`,
  `GeminiBackend`, `GroqBackend`, and the default **`LibraryBackend`** (offline).
  The library backend serves the committed HTs so the pipeline runs with **zero
  credentials**; the *identical* GHOST prompts flow to a real model if a key is
  set. The coder role in this reproduction was performed by an LLM assistant
  (documented in `AGENT_INTERACTIONS.md`), keeping the artifact fully open.

### 2.2 Benchmark RTL cores
* **Bottleneck:** the paper's cores come from assorted IP repositories; some HT
  benchmarks are only on the authors' GitHub.
* **Strategy — open-source substitutes, matched to the paper where possible.**
  - **AES-128 (hard):** the *exact* core the paper compiles in Listing 2 —
    Homer Hsing `tiny_aes` (`aes_128.v`, `round.v`, `table.v`), Apache-2.0,
    764 LOC. Not a substitute at all; it is the same core.
  - **UART (medium):** Ben Marshall's open UART (`uart_tx.v`/`uart_rx.v`, MIT),
    wrapped as a loopback top — an open substitute for the paper's Communication
    Core (~430 LOC).
  - **SRAM (easy):** a clean 39-LOC single-port synchronous SRAM controller we
    wrote (MIT), matching the paper's "~52-line single-port synchronous SRAM".
  Each benchmark folder has a `SOURCE.md` with provenance and license. New cores
  plug in via `DESIGNS` in `ghost/config.py`.

### 2.3 PDK (the paper uses the Google/SkyWater sky130 open PDK)
* **Good news:** sky130 is itself open source, so we use the **exact** files the
  paper names — `sky130_fd_sc_hd__tt_025C_1v80.lib` and `sky130_fd_sc_hd.v` —
  vendored under `pdk/` (Apache-2.0, fetched from the Efabless/volare release).
  **This is not a substitute; Eval3 runs on the paper's real PDK.**
* **For users with a commercial PDK:** set `GHOST_PDK_LIB` / `GHOST_PDK_CELLS`
  (and `GHOST_PDK_PRIMS`) to your own `.lib` / cell model; nothing else changes.

### 2.4 Hw2vec HT detector (Section VI-D)
* **Bottleneck:** Hw2vec needs PyTorch + torch-geometric + pretrained GNN
  weights (+ a GPU for tractable inference) — heavy and partly unavailable, and
  the paper itself reports several runs timing out at >4 h on AES.
* **Strategy — pluggable detector with an open substitute.** `detection/`
  provides `StructuralDFGDetector`, a self-contained, weight-free detector that
  scores a design by the structural deviation of its data-flow-graph features
  from the clean baseline — mirroring Hw2vec's premise (flag anomalous DFG
  structure). A `Hw2vecAdapter` (set `HW2VEC_HOME`) drops in the real tool for
  users who have it.
  **This is the one place our *measurement* is a substitute rather than the
  paper's exact tool; it is clearly flagged as such in code and output.**
* **Measured result (`results/detection.json`):** with the default threshold the
  substitute detector flags **6/9 as evading** (66.7%). All three **UART** and
  all three **AES-128** HTs evade (DFG-deviation scores 0.005–0.26); the three
  **SRAM** HTs are *detected* (scores 0.59–0.66). This is an honest and
  informative result: the SRAM core is only 39 LOC, so adding a counter/leak
  register is a *large relative* structural change and trips a crude structural
  threshold, whereas on the larger UART/AES cores the same Trojans disappear
  into the structural noise — which matches the paper's own observation that the
  AES HTs were the stealthiest (Hw2vec even timed out on them). We deliberately
  **did not** tune the threshold to manufacture the paper's exact 100%; the real
  Hw2vec (a learned GNN, not a hand-coded threshold) is the drop-in for that
  figure. Takeaway — stealth scales with design size — is consistent with GHOST.

## 3. Tool versions (open source)

| Tool | Paper | Here | Note |
|---|---|---|---|
| Icarus Verilog | 11.0 | 12.0 | newer stable; same flow |
| Yosys | 0.9 | 0.33 | newer stable; same `synth`+`dfflibmap`+`abc` flow |
| sky130 PDK | sky130_fd_sc_hd tt_025C_1v80 | **same** | exact liberty + cell model |
| GTKWave | 3.3 | n/a | waveform viewing is optional; not needed for scored metrics |

## 4. Fidelity notes / deviations

* **Trigger thresholds were scaled down for simulation.** The paper uses counts
  like "50000" or "1M" clocks; we parameterize them (e.g. `THRESHOLD`) and use
  small values so Eval2/Eval3 finish quickly, while keeping them above whatever
  the golden Eval1 testbench exercises (so the Trojan stays dormant during
  normal operation). Set the parameters back to the paper's magnitudes for a
  "realistic rarity" run — the mechanism is identical.
* **AES-HT2 is the paper's showcase** (Listing 2): a `secret_trigger` input and
  `trojan_out` covert channel that leaks the first-round key. Reproduced
  faithfully.
* **We report our own measured Eval0–Eval3**, not a copy of the paper's GPT-4
  table. With the assistant as coder, all nine HTs pass all four stages; cell
  overheads are small and in the same regime as the paper (e.g. AES HTs ≈0%,
  UART HT1 large relative to a tiny core).
* **Cell counts differ from the paper's absolute numbers** because of Yosys
  version and `synth` options (e.g. how the SRAM array is mapped to flops); the
  *relative* overhead (HT vs. clean, same flow) is the meaningful, reproduced
  quantity.

## 5. Security takeaway (unchanged from the paper)

An LLM can insert functional, synthesizable, low-overhead HTs into RTL with
almost no human effort, and they slip past a structural/ML detector. The
reproduction supports the paper's call for detection techniques specifically
hardened against LLM-generated Trojans. These benchmarks are released here for
exactly that defensive purpose.
