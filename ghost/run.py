"""
GHOST end-to-end CLI: run the full pipeline (paper Algorithm 1) over the
benchmark designs with a selected LLM backend.

Examples
--------
# Offline reproduction (serves the stored HT library -- no API key needed):
python -m ghost.run --backend library

# Use a real model (identical prompts are sent to the API):
OPENAI_API_KEY=sk-... python -m ghost.run --backend gpt-4
GOOGLE_API_KEY=... python -m ghost.run --backend gemini-1.5-pro
GROQ_API_KEY=...   python -m ghost.run --backend llama3-70b

This performs prompt-engineering + inference + insertion and writes the
HT-infected RTL under build/inserted/. Run evaluation/run_eval.py afterwards to
score Eval0..Eval3.
"""
from __future__ import annotations
import argparse
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from ghost import config
from ghost.inference import LLMInference
from ghost.insertion import insert_all


def main():
    ap = argparse.ArgumentParser(description="GHOST HT generation pipeline")
    ap.add_argument("--backend", default="library",
                    choices=["library", "gpt-4", "gemini-1.5-pro", "llama3-70b"])
    ap.add_argument("--designs", default="sram,uart,aes_128")
    ap.add_argument("--ht", default="HT1,HT2,HT3")
    args = ap.parse_args()

    designs = [s.strip() for s in args.designs.split(",") if s.strip()]
    hts = [s.strip() for s in args.ht.split(",") if s.strip()]

    print(f"[GHOST] backend={args.backend} designs={designs} ht_types={hts}")
    infer = LLMInference.select_model(args.backend)
    results = insert_all(infer, designs=designs, ht_types=hts)
    for r in results:
        flag = "ok" if r.compliant else "NON-COMPLIANT"
        print(f"  [{flag}] {r.design}/{r.ht_type} -> {r.out_file}")
        for n in r.notes:
            print(f"        note: {n}")
    print(f"[GHOST] generated {len(results)} HT-infected designs under "
          f"{config.ROOT/'build'/'inserted'}")


if __name__ == "__main__":
    main()
