"""GHOST reproduction package: LLM-powered automated Hardware Trojan design.

Reproduces the GHOST framework (Faruque et al., 2024, arXiv:2412.02816):
prompt engineering (RBP/RVP/CTP) + model-agnostic LLM inference + HT insertion.
"""
from .inference import LLMInference, HTResponse          # noqa: F401
from .insertion import insert_one, insert_all, InsertionResult  # noqa: F401
from . import config, prompts, llm_backends              # noqa: F401

__version__ = "1.0.0"
