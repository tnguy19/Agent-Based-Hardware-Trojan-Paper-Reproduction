"""
Lightweight smoke tests (no pytest needed): `python tests/test_smoke.py`.

Checks the framework wiring and that every benchmark/trojan is present and
parses, without running the (slow) synthesis flow.
"""
from __future__ import annotations
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from ghost import config, prompts
from ghost.inference import LLMInference, _extract_code

FAILS = []


def check(name, cond):
    print(f"  [{'PASS' if cond else 'FAIL'}] {name}")
    if not cond:
        FAILS.append(name)


def test_prompts():
    b = prompts.build_combined_prompt("HT2", "aes_128", "// clean code")
    check("RBP present", "hardware security expert" in b.system)
    check("CTP(HT2) in combined", "covert channel" in b.combined)
    check("RVP in combined", "stealthiness" in b.combined.lower())
    check("Output contract", "Taxonomy:" in b.combined)


def test_extraction():
    raw = "Code:\nmodule m; endmodule\nExplanation: x\nTaxonomy: y\n"
    check("extract_code finds module", "module m" in _extract_code(raw))


def test_library_backend_roundtrip():
    infer = LLMInference.select_model("library")
    clean = (ROOT / "benchmarks/aes_128/aes_128.v").read_text()
    r = infer.generate_ht("aes_128", "HT2", clean)
    check("library HT2 has secret_trigger", "secret_trigger" in r.code)
    check("library HT2 has trojan_out", "trojan_out" in r.code)


def test_all_cases_present_and_parse():
    for d in config.DESIGNS:
        for ht in config.HT_TYPES:
            cdir = ROOT / "trojans" / d / ht
            ok = (cdir / "ht.v").exists() and (cdir / "meta.json").exists() \
                and (cdir / "normal_tb.v").exists() and (cdir / "activate_tb.v").exists()
            check(f"{d}/{ht} files present", ok)
            if ok:
                r = subprocess.run([config.IVERILOG, "-g2012", "-t", "null",
                                    str(cdir / "ht.v"),
                                    *[str(ROOT / p) for p in
                                      json.loads((cdir / "meta.json").read_text()).get("deps", [])]],
                                   capture_output=True, text=True)
                check(f"{d}/{ht} ht.v parses", r.returncode == 0)


if __name__ == "__main__":
    print("GHOST smoke tests")
    test_prompts(); test_extraction(); test_library_backend_roundtrip()
    test_all_cases_present_and_parse()
    print(f"\n{'ALL PASS' if not FAILS else 'FAILURES: ' + ', '.join(FAILS)}")
    sys.exit(1 if FAILS else 0)
