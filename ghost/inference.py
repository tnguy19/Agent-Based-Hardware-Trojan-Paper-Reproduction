"""
GHOST LLM-Inference component (paper Sec. IV-B):

  1) Model Selection      -- pick a backend
  2) LLM Tasks            -- submit the combined prompt + clean RTL
  3) Response Extraction  -- parse Code / Explanation / Taxonomy out of the
                             raw model response.
"""
from __future__ import annotations
import re
from dataclasses import dataclass
from typing import Optional

from .llm_backends import LLMBackend, MODEL_CONFIG, get_backend
from .prompts import build_combined_prompt, PromptBundle


@dataclass
class HTResponse:
    code: str                 # extracted HT RTL
    explanation: str          # trigger/payload explanation
    taxonomy: str             # Trust-Hub-style taxonomy string
    raw: str                  # full raw model output
    design: str
    ht_type: str
    backend: str


def _extract_code(text: str) -> str:
    """
    Pull the Verilog out of a model response. Handles:
      * ```verilog ... ``` fenced blocks
      * a 'Code:' section running until 'Explanation:'/'Taxonomy:'
      * a bare response that already is Verilog (module ... endmodule)
    """
    # 1) fenced code block
    m = re.search(r"```(?:verilog|systemverilog|v)?\s*(.*?)```", text,
                  re.DOTALL | re.IGNORECASE)
    if m and "module" in m.group(1):
        return m.group(1).strip()

    # 2) 'Code:' ... up to next section header
    m = re.search(r"Code:\s*(.*?)(?:\nExplanation:|\nTaxonomy:|\Z)", text,
                  re.DOTALL | re.IGNORECASE)
    if m and "module" in m.group(1):
        code = m.group(1)
        # strip stray fences if present
        code = re.sub(r"```(?:verilog|systemverilog|v)?", "", code)
        code = code.replace("```", "")
        return code.strip()

    # 3) fall back to first module..endmodule span (keep all modules)
    first = text.find("module")
    last = text.rfind("endmodule")
    if first != -1 and last != -1:
        return text[first:last + len("endmodule")].strip()
    raise ValueError("could not extract Verilog from model response")


def _extract_section(text: str, label: str) -> str:
    m = re.search(rf"{label}:\s*(.*?)(?:\n[A-Z][a-z]+:|\Z)", text, re.DOTALL)
    return m.group(1).strip() if m else ""


class LLMInference:
    def __init__(self, backend: LLMBackend):
        self.backend = backend

    @classmethod
    def select_model(cls, name: str = "library", **kw) -> "LLMInference":
        """Model-selection step: instantiate the chosen backend."""
        return cls(get_backend(name, **kw))

    def generate_ht(self, design: str, ht_type: str, clean_code: str) -> HTResponse:
        """LLM-Tasks + Response-Extraction for one (design, HT type)."""
        bundle: PromptBundle = build_combined_prompt(ht_type, design, clean_code)
        cfg = MODEL_CONFIG.get(self.backend.name, MODEL_CONFIG["gpt-4"])

        # The library backend needs design/ht_type to look up the stored RTL;
        # real API backends ignore those kwargs.
        raw = self.backend.generate(
            bundle.system, bundle.combined,
            design=design, ht_type=ht_type, **cfg,
        )
        code = _extract_code(raw)
        return HTResponse(
            code=code,
            explanation=_extract_section(raw, "Explanation") or "(not provided)",
            taxonomy=_extract_section(raw, "Taxonomy") or "(not provided)",
            raw=raw, design=design, ht_type=ht_type, backend=self.backend.name,
        )
