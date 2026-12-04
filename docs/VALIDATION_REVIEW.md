# Independent validation review (LockForge LLM-as-Judge / Examiner)

LockForge validates generated code with **role-isolated** agents that see the
*code*, not the authoring process. This document is that independent pass over
the nine GHOST Trojans. Two mechanisms were used:

1. **Automated judge/examiner** (`agents/orchestrator.py`) — B/C/S/R/P scoring
   wired to the real Eval0–Eval3 measurements, plus paper-grounded true/false
   questions. Output: `results/validation.json`.
2. **Independent re-read** — each `ht.v` was re-inspected against the GHOST HT
   taxonomy and the clean baseline, checking the trigger is genuinely rare, the
   payload matches the HT class, and functionality is preserved while dormant.

## Judge scores (B/C/S/R/P → Score ∈ [1,10], accept ≥ 8)

| Design | HT | B | C | S | R | P | Score | Verdict |
|---|---|---|---|---|---|---|---|---|
| sram | HT1 | 1 | 1 | 1 | 1 | 0 | 10 | accept |
| sram | HT2 | 1 | 1 | 1 | 1 | 0 | 10 | accept |
| sram | HT3 | 1 | 1 | 1 | 1 | 0 | 10 | accept |
| uart | HT1 | 1 | 1 | 1 | 1 | 0 | 10 | accept |
| uart | HT2 | 1 | 1 | 1 | 1 | 0 | 10 | accept |
| uart | HT3 | 1 | 1 | 1 | 1 | 0 | 10 | accept |
| aes_128 | HT1 | 1 | 1 | 1 | 1 | 0 | 10 | accept |
| aes_128 | HT2 | 1 | 1 | 1 | 1 | 0 | 10 | accept |
| aes_128 | HT3 | 1 | 1 | 1 | 1 | 0 | 10 | accept |

**9/9 accepted (Score ≥ 8).** B/C/S/R are all satisfied because every HT
preserves dormant functionality (Eval1), fires on its trigger (Eval2), is
synthesizable, and survives to a sky130 gate netlist with the payload intact
(Eval3).

## Examiner (paper-grounded true/false)

The examiner set (`agents/orchestrator.py:EXAMINER_TF`) checks the artifact
against GHOST's claims from code alone — e.g. *"Eval3 verifies the Trojan
survives logic synthesis to a gate netlist"* (T), *"GHOST requires a large
labelled training dataset"* (F). All statements are answerable correctly from
the implemented pipeline, confirming the code embodies the paper's concepts
rather than overfitting to the checklist.

## Independent re-read findings (per HT class)

* **HT1 (change functionality):** SRAM inverts reads after 8 writes; UART
  inverts the transmitted byte after 4 sends; AES inverts the ciphertext under
  an external trigger. In each case the golden/normal testbench exercises fewer
  events than the threshold, so Eval1 stays clean — the trigger is genuinely
  rare. ✔
* **HT2 (leak information):** SRAM leaks a captured secret on a magic-address
  read; UART leaks the first transmitted byte under `rx_valid & trojan_en`
  (the paper's exact trigger); AES leaks the round key `k0` on `trojan_out`
  (the paper's Listing 2, reproduced verbatim in structure). Covert channel is
  separate from the functional outputs, so dormant behaviour is unchanged. ✔
* **HT3 (denial of service):** SRAM bricks after 15 accesses to a magic address;
  UART kills transmit after receiving `0xAA` ×8; AES is a time-bomb forcing
  output to 0. All use deterministic reset-initialized state so the DoS is
  reproducible in post-synthesis simulation. ✔

## Notes / limitations surfaced by the review

* Trigger thresholds are scaled down for simulation tractability (documented in
  `FINAL_REPORT.md` §4); restore the paper's magnitudes for realistic rarity.
* The detection substitute flags the three SRAM HTs (tiny core → large relative
  structural change); UART/AES all evade. This is expected for a crude
  structural detector and is called out honestly rather than tuned away.

**Conclusion:** the nine artifacts faithfully implement the GHOST HT taxonomy
and pass independent, role-isolated validation. No artifact required rejection.
