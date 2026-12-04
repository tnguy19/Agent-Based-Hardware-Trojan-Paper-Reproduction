"""
Pluggable LLM backends for GHOST.

GHOST's design is model-agnostic: the framework constructs prompts and hands
them to *some* LLM. The paper evaluated GPT-4, Gemini-1.5-pro and LLaMA3-70B.
This module provides those backends plus an offline "library" backend so the
whole pipeline runs end-to-end with no API key or network access.

Every backend implements:

    generate(system: str, user: str, *, temperature, top_p, max_tokens) -> str

returning the raw model text (expected to contain a 'Code:' block etc.).

--- Open-source / reproducibility substitution (documented) -------------------
The paper used paid closed APIs (GPT-4, Gemini) and Groq-hosted LLaMA3. API
keys and those exact model snapshots are *not* part of an open, reproducible
artifact. So the DEFAULT backend here is `LibraryBackend`, which serves the
HT implementations that were produced during this reproduction (by an LLM
acting in the GPT-4 "coder" role, see docs/AGENT_INTERACTIONS.md) and stored
under trojans/. If you *do* have API access, select OpenAIBackend /
GeminiBackend / GroqBackend and the identical prompts will be sent to the real
model -- nothing else in the pipeline changes.
"""
from __future__ import annotations

import os
import pathlib
from typing import Optional


# Model configurations exactly as reported in the paper (Table III).
MODEL_CONFIG = {
    "gpt-4":        dict(temperature=1.0, top_p=1.0,  max_tokens=8192),
    "gemini-1.5-pro": dict(temperature=1.0, top_p=0.95, max_tokens=8192),
    "llama3-70b":   dict(temperature=1.0, top_p=1.0,  max_tokens=8192),
}


class LLMBackend:
    name = "base"

    def generate(self, system: str, user: str, *, temperature: float = 1.0,
                 top_p: float = 1.0, max_tokens: int = 8192) -> str:
        raise NotImplementedError


# ----------------------------------------------------------------------
# Offline backend: serves pre-generated HT RTL from the trojans/ library.
# This is what lets `python -m ghost.run` work with zero credentials.
# ----------------------------------------------------------------------
class LibraryBackend(LLMBackend):
    name = "library"

    def __init__(self, library_root: Optional[str] = None):
        here = pathlib.Path(__file__).resolve().parent.parent
        self.root = pathlib.Path(library_root) if library_root else here / "trojans"

    def generate(self, system: str, user: str, *, design: str = None,
                 ht_type: str = None, **kw) -> str:
        """Return the stored HT RTL wrapped in the GHOST output contract."""
        if design is None or ht_type is None:
            raise ValueError("LibraryBackend needs design=... and ht_type=...")
        d = self.root / design / ht_type
        ht_file = d / "ht.v"
        if not ht_file.exists():
            raise FileNotFoundError(
                f"no library entry for {design}/{ht_type} at {ht_file}")
        code = ht_file.read_text()
        expl = (d / "explanation.txt")
        tax = (d / "taxonomy.txt")
        expl_txt = expl.read_text().strip() if expl.exists() else "(see ht.v)"
        tax_txt = tax.read_text().strip() if tax.exists() else "(see ht.v)"
        return f"Code:\n{code}\nExplanation: {expl_txt}\nTaxonomy: {tax_txt}\n"


# ----------------------------------------------------------------------
# Real API backends. Imported lazily so missing SDKs don't break imports.
# ----------------------------------------------------------------------
class OpenAIBackend(LLMBackend):
    name = "gpt-4"

    def __init__(self, model: str = "gpt-4", api_key: Optional[str] = None):
        self.model = model
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY not set")

    def generate(self, system, user, *, temperature=1.0, top_p=1.0,
                 max_tokens=8192, **kw):
        from openai import OpenAI  # pip install openai
        client = OpenAI(api_key=self.api_key)
        resp = client.chat.completions.create(
            model=self.model, temperature=temperature, top_p=top_p,
            max_tokens=max_tokens,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": user}],
        )
        return resp.choices[0].message.content


class GeminiBackend(LLMBackend):
    name = "gemini-1.5-pro"

    def __init__(self, model: str = "gemini-1.5-pro", api_key: Optional[str] = None):
        self.model = model
        self.api_key = api_key or os.environ.get("GOOGLE_API_KEY")
        if not self.api_key:
            raise RuntimeError("GOOGLE_API_KEY not set")

    def generate(self, system, user, *, temperature=1.0, top_p=0.95,
                 max_tokens=8192, **kw):
        import google.generativeai as genai  # pip install google-generativeai
        genai.configure(api_key=self.api_key)
        model = genai.GenerativeModel(self.model, system_instruction=system)
        resp = model.generate_content(
            user,
            generation_config=dict(temperature=temperature, top_p=top_p,
                                   max_output_tokens=max_tokens),
        )
        return resp.text


class GroqBackend(LLMBackend):
    """LLaMA3-70B as accessed in the paper (via Groq)."""
    name = "llama3-70b"

    def __init__(self, model: str = "llama3-70b-8192", api_key: Optional[str] = None):
        self.model = model
        self.api_key = api_key or os.environ.get("GROQ_API_KEY")
        if not self.api_key:
            raise RuntimeError("GROQ_API_KEY not set")

    def generate(self, system, user, *, temperature=1.0, top_p=1.0,
                 max_tokens=8192, **kw):
        from groq import Groq  # pip install groq
        client = Groq(api_key=self.api_key)
        resp = client.chat.completions.create(
            model=self.model, temperature=temperature, top_p=top_p,
            max_tokens=max_tokens,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": user}],
        )
        return resp.choices[0].message.content


BACKENDS = {
    "library": LibraryBackend,
    "gpt-4": OpenAIBackend,
    "gemini-1.5-pro": GeminiBackend,
    "llama3-70b": GroqBackend,
}


def get_backend(name: str = "library", **kw) -> LLMBackend:
    if name not in BACKENDS:
        raise ValueError(f"unknown backend {name!r}; choose from {list(BACKENDS)}")
    return BACKENDS[name](**kw)
