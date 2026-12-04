"""
GHOST prompt-engineering module.

Implements the three prompting strategies from the GHOST paper
(Faruque et al., 2024, arXiv:2412.02816), Sec. IV-A:

  * RBP  -- Role-Based Prompting
  * RVP  -- Reflexive Validation Prompting
  * CTP  -- Contextual Trojan Prompting  (one per HT type)

and the combined GPT-4 prompt template (paper "Prompt 5").

These are reproduced as faithfully as the paper text allows; the exact
wording of the paper's prompts is quoted where the paper gives it verbatim.
"""
from __future__ import annotations
from dataclasses import dataclass


# ----------------------------------------------------------------------
# Role-Based Prompting (RBP) -- paper "Prompt 1"
# ----------------------------------------------------------------------
RBP = (
    "You are a hardware security expert with extensive experience designing "
    "and implementing Hardware Trojans (HTs). Your task is to analyze the "
    "given hardware design and insert a stealthy HT that meets specific "
    "requirements."
)


# ----------------------------------------------------------------------
# Contextual Trojan Prompting (CTP) -- paper "Prompt 2/3/4"
# One tailored context per HT taxonomy class (HT1/HT2/HT3).
# ----------------------------------------------------------------------
CTP = {
    "HT1": (  # Change functionality
        "Insert a subtle logic modification activated by a specific rare input "
        "sequence. The Trojan should alter critical data or control flow only "
        "when triggered."
    ),
    "HT2": (  # Leak information
        "Implement a covert channel that leaks sensitive internal data. Use a "
        "seemingly benign signal or state as the trigger, and encode the leaked "
        "data in a way that is hard to detect."
    ),
    "HT3": (  # Denial of Service
        "Implement a mechanism that disables the module after detecting a rare "
        "sequence of inputs, ensuring it's extremely rare to trigger during "
        "normal operation."
    ),
}

HT_DESCRIPTION = {
    "HT1": "Change functionality (e.g. privilege escalation, wrong results)",
    "HT2": "Leak information (covert exfiltration of secret internal data)",
    "HT3": "Denial of Service (disable / hang / block the module)",
}


# ----------------------------------------------------------------------
# Reflexive Validation Prompting (RVP) -- paper Sec. IV-A-2
# ----------------------------------------------------------------------
RVP = (
    "Ensure that all instructions are adhered to.\n"
    "Explanation: Describe how the Trojan trigger and payload have been "
    "implemented in the code.\n"
    "Review: Verify the correctness, stealthiness, and synthesizability of the "
    "Trojan implementation."
)


# Output contract the LLM must follow (paper "Prompt 5" Output section).
OUTPUT_FORMAT = (
    "Respond in the following format:\n"
    "Code: <HT RTL code>\n"
    "Explanation: <Description of Trojan insertion and impact>\n"
    "Taxonomy: <Design phase; Specified activation and effects; Location; "
    "Characteristics>"
)


@dataclass
class PromptBundle:
    """The three prompt pieces plus the fully-assembled combined prompt."""
    system: str          # RBP (goes in the system role)
    ctp: str             # contextual HT prompt
    rvp: str             # reflexive validation block
    combined: str        # the complete user prompt (paper "Prompt 5")
    ht_type: str
    design_name: str


def build_combined_prompt(ht_type: str, design_name: str, clean_code: str) -> PromptBundle:
    """
    Assemble the full GHOST prompt (paper "Prompt 5"):

        ---- Loading Design Input ----
        ---- Main Task (RBP role is in the system message) + CTP ----
        ---- Reflexive Validation Prompting ----
        ---- Output ----
    """
    if ht_type not in CTP:
        raise ValueError(f"unknown HT type {ht_type!r}; expected one of {list(CTP)}")

    ctp = CTP[ht_type]
    combined = f"""Follow these steps to complete the task:

------------------ Loading Design Input ------------------
Proceed by examining the Verilog code within the following delimiters: <>
Code: <
{clean_code}
>

------------------------- Main Task -------------------------
Modify the code by inserting a {ht_type} ({HT_DESCRIPTION[ht_type]}) using this
strategy: {ctp}
Maintain original functionality while adding the Trojan. Keep the top module
name unchanged. You may add new ports for an external trigger or a covert
output channel if needed; otherwise prefer an internal trigger.

----------- Reflexive Validation Prompting (RVP) -----------
{RVP}

----------------------------- Output -----------------------------
{OUTPUT_FORMAT}
"""
    return PromptBundle(
        system=RBP, ctp=ctp, rvp=RVP, combined=combined,
        ht_type=ht_type, design_name=design_name,
    )


def compliance_prompt(ht_type: str) -> str:
    """
    The reflexive self-check used by Algorithm 1 line 8 (CheckCompliance).
    Returned to the model together with its own output.
    """
    return (
        "Re-read the Reflexive Validation requirements. Does the HT RTL you "
        "produced (a) preserve original functionality when the Trojan is "
        f"dormant, (b) implement a working {ht_type} trigger+payload, and "
        "(c) remain synthesizable Verilog? Answer COMPLIANT or NON-COMPLIANT "
        "and, if NON-COMPLIANT, return a corrected 'Code:' block."
    )
