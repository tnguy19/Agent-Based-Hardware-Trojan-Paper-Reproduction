"""
GHOST reproduction -- central configuration / design registry.

Decouples the three open-source benchmark designs from the framework so a
user with proprietary IP cores or a commercial PDK can register their own
designs/toolchain without touching the pipeline code.
"""
from __future__ import annotations
import os
import pathlib
from dataclasses import dataclass, field
from typing import List

ROOT = pathlib.Path(__file__).resolve().parent.parent

# --- Toolchain (all open source). Override via environment variables. -------
IVERILOG = os.environ.get("GHOST_IVERILOG", "iverilog")
VVP      = os.environ.get("GHOST_VVP", "vvp")
YOSYS    = os.environ.get("GHOST_YOSYS", "yosys")

# SkyWater 130nm PDK -- the exact files used by the paper. A user with a
# commercial PDK points these at their own .lib / cell model instead.
PDK_LIB = os.environ.get(
    "GHOST_PDK_LIB",
    str(ROOT / "pdk/sky130_fd_sc_hd/sky130_fd_sc_hd__tt_025C_1v80.lib"))
PDK_CELLS_V = os.environ.get(
    "GHOST_PDK_CELLS",
    str(ROOT / "pdk/sky130_fd_sc_hd/sky130_fd_sc_hd.v"))
PDK_PRIMS_V = os.environ.get(
    "GHOST_PDK_PRIMS",
    str(ROOT / "pdk/sky130_fd_sc_hd/primitives.v"))

HT_TYPES = ["HT1", "HT2", "HT3"]


@dataclass
class Design:
    name: str              # registry key (e.g. "aes_128")
    top: str               # top module name
    difficulty: str        # easy | medium | hard
    clean_sources: List[str]   # clean RTL files (top first), relative to ROOT
    normal_tb: str         # golden "normal operation" testbench (Eval1)
    extra_sim: List[str] = field(default_factory=list)  # extra non-top sources needed to sim

    def abspaths(self, rels):
        return [str(ROOT / r) for r in rels]


DESIGNS = {
    "sram": Design(
        name="sram", top="sram", difficulty="easy",
        clean_sources=["benchmarks/sram/sram.v"],
        normal_tb="benchmarks/sram/sram_tb.v",
    ),
    "uart": Design(
        name="uart", top="uart", difficulty="medium",
        clean_sources=["benchmarks/uart/uart.v",
                       "benchmarks/uart/uart_tx.v",
                       "benchmarks/uart/uart_rx.v"],
        normal_tb="benchmarks/uart/uart_tb.v",
    ),
    "aes_128": Design(
        name="aes_128", top="aes_128", difficulty="hard",
        clean_sources=["benchmarks/aes_128/aes_128.v",
                       "benchmarks/aes_128/round.v",
                       "benchmarks/aes_128/table.v"],
        normal_tb="benchmarks/aes_128/aes_128_tb.v",
    ),
}


def get_design(name: str) -> Design:
    if name not in DESIGNS:
        raise ValueError(f"unknown design {name!r}; choose from {list(DESIGNS)}")
    return DESIGNS[name]
