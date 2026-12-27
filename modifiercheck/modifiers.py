"""The modifier table and the small facts the rules need.

These are the modifiers a claim scrubber meets every day, with what they say
and the mistake people actually make with each one. It is not the whole HCPCS
modifier set: an unknown code is reported as unknown, which is itself worth
seeing on a claim file.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional

# Modifiers that are legitimate and common enough to describe here.
KNOWN: Dict[str, str] = {
    "22": "Increased procedural services",
    "23": "Unusual anaesthesia",
    "24": "Unrelated E/M by the same physician during a postoperative period",
    "25": "Significant, separately identifiable E/M service on the same day as a procedure",
    "26": "Professional component only",
    "47": "Anaesthesia by the surgeon",
    "50": "Bilateral procedure",
    "51": "Multiple procedures",
    "52": "Reduced services",
    "53": "Discontinued procedure",
    "54": "Surgical care only",
    "55": "Postoperative management only",
    "56": "Preoperative management only",
    "57": "Decision for surgery",
    "58": "Staged or related procedure during the postoperative period",
    "59": "Distinct procedural service",
    "62": "Two surgeons",
    "63": "Procedure performed on an infant under 4 kg",
    "66": "Team surgeon",
    "76": "Repeat procedure by the same physician",
    "77": "Repeat procedure by another physician",
    "78": "Unplanned return to the operating room",
    "79": "Unrelated procedure during the postoperative period",
    "80": "Assistant surgeon",
    "81": "Minimum assistant surgeon",
    "82": "Assistant surgeon when a qualified resident is not available",
    "90": "Reference laboratory",
    "91": "Repeat clinical diagnostic laboratory test",
    "92": "Alternative laboratory platform testing",
    "93": "Audio-only telemedicine",
    "95": "Synchronous telemedicine",
    "96": "Habilitative services",
    "97": "Rehabilitative services",
    "99": "Multiple modifiers",
    "AS": "Physician assistant, nurse practitioner or clinical nurse specialist services",
    "AT": "Acute treatment, chiropractic",
    "CG": "Policy criteria applied",
    "F1": "Left hand, second digit",
    "F2": "Left hand, third digit",
    "F3": "Left hand, fourth digit",
    "F4": "Left hand, fifth digit",
    "F5": "Right hand, thumb",
    "F6": "Right hand, second digit",
    "F7": "Right hand, third digit",
    "F8": "Right hand, fourth digit",
    "F9": "Right hand, fifth digit",
    "FA": "Left hand, thumb",
    "LT": "Left side",
    "RT": "Right side",
    "GA": "Waiver of liability statement on file",
    "GX": "Notice of liability issued, voluntary",
    "GY": "Item or service statutorily excluded",
    "GZ": "Item or service expected to be denied as not reasonable and necessary",
    "KX": "Requirements specified in the medical policy have been met",
    "Q6": "Servicing professional or supplier who is a locum tenens",
    "TC": "Technical component only",
    "XE": "Separate encounter, distinct service",
    "XS": "Separate structure, distinct service",
    "XP": "Separate practitioner, distinct service",
    "XU": "Unusual non-overlapping service",
    "P1": "Anesthesia performed on a normal, healthy patient",
    "P2": "Anesthesia performed on a patient with mild systemic disease",
    "P3": "Anesthesia performed on a patient with severe systemic disease",
}

# X modifiers are the payer-preferred replacements for 59.
X_MODIFIERS = ("XE", "XS", "XP", "XU")
DISTINCT_SERVICE = ("59",) + X_MODIFIERS

# Evaluation and management families that can legitimately carry modifier 25.
EM_PREFIXES = ("9920", "9921", "9924", "9925", "9928", "9938", "9939", "9940", "9941", "9942", "9948", "9949")

# Codes where a professional/technical split makes sense: imaging and lab.
SPLIT_FRIENDLY_PREFIXES = ("7", "9", "1", "8")

# A partial list of add-on codes, which are exempt from multiple-procedure
# reduction and should not carry modifier 51.
ADD_ON_CODES = frozenset({
    "11046", "11047", "12032", "13160", "15004", "15845", "19030", "20604",
    "20606", "20611", "20931", "22585", "22614", "22842", "22843", "23430",
    "24301", "26115", "26910", "27386", "27658", "28292", "29826", "31500",
    "33226", "36299", "37243", "43754", "49041", "50200", "57288", "63035",
    "63048", "64461", "64462", "64615", "96361", "96366", "96368", "96375",
    "96376", "96379", "99152", "99153", "99445", "99453",
})

# Bilateral-procedure codes are commonly billed with 50 rather than LT and RT.
BILATERAL_PAIRS = ("LT", "RT")


@dataclass(frozen=True)
class Modifier:
    code: str
    description: str


def normalise(raw: str) -> str:
    return (raw or "").strip().upper()


def split_modifiers(value: str) -> List[str]:
    """A modifier cell can hold one code or several: '25', 'LT,59', 'LT 59'."""
    text = (value or "").strip().upper()
    if not text:
        return []
    for separator in (",", "/", "|", ";", " "):
        text = text.replace(separator, " ")
    return [part for part in text.split() if part]


def is_known(code: str) -> bool:
    return normalise(code) in KNOWN


def describe(code: str) -> Optional[str]:
    return KNOWN.get(normalise(code))


def is_em_code(code: str) -> bool:
    value = (code or "").strip()
    return len(value) >= 4 and value.startswith(EM_PREFIXES)


def is_add_on(code: str) -> bool:
    return (code or "").strip() in ADD_ON_CODES


def all_modifiers() -> List[Modifier]:
    return [Modifier(code, description) for code, description in sorted(KNOWN.items())]
