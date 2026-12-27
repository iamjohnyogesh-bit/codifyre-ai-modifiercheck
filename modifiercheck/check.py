"""Read claim lines and find the modifier mistakes that cost a denial."""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from . import modifiers as mod

REQUIRED_COLUMNS = ("cpt",)
KNOWN_COLUMNS = ("claim_id", "cpt", "modifiers", "units", "charge", "pos")

ERROR = "error"
WARNING = "warning"
SEVERITIES = (ERROR, WARNING)

RULE_LABEL = {
    "bad_format": "modifier is not a two-character code",
    "unknown_modifier": "modifier is not in the table",
    "duplicate_modifier": "the same modifier twice on one line",
    "too_many_modifiers": "more than four modifiers on one line",
    "em_25_on_non_em": "25 on a code that is not an E/M",
    "59_with_x": "59 and an X modifier on the same line",
    "both_26_and_tc": "professional and technical component on the same line",
    "both_lt_and_rt": "left and right on the same line",
    "bilateral_with_side": "50 together with LT or RT",
    "bilateral_with_51": "50 together with 51",
    "51_on_add_on": "51 on an add-on code",
    "both_76_and_77": "76 and 77 on the same line",
    "25_without_procedure": "25 on a claim with no procedure to be separate from",
    "duplicate_line": "the same code and modifiers twice on one claim",
    "59_on_every_line": "59 on every line of the claim",
    "repeat_without_original": "76 or 77 with no earlier line for the same code",
}


class ClaimError(ValueError):
    """Raised when the claim file cannot be read."""


def parse_money(value: str) -> float:
    text = (value or "").strip().replace(",", "").replace("$", "")
    if not text:
        return 0.0
    if text.startswith("(") and text.endswith(")"):
        text = "-" + text[1:-1]
    return float(text)


@dataclass(frozen=True)
class Finding:
    severity: str
    rule: str
    message: str

    def __post_init__(self) -> None:
        if self.severity not in SEVERITIES:
            raise ValueError(f"unknown severity {self.severity!r}")

    @property
    def label(self) -> str:
        return RULE_LABEL.get(self.rule, self.rule)


@dataclass
class Line:
    claim_id: str
    cpt: str
    raw_modifiers: str
    modifiers: List[str] = field(default_factory=list)
    units: float = 1.0
    charge: float = 0.0
    pos: str = ""
    row_number: int = 0
    findings: List[Finding] = field(default_factory=list)

    @property
    def errors(self) -> List[Finding]:
        return [item for item in self.findings if item.severity == ERROR]

    @property
    def warnings(self) -> List[Finding]:
        return [item for item in self.findings if item.severity == WARNING]

    @property
    def clean(self) -> bool:
        return not self.findings

    @property
    def label(self) -> str:
        suffix = " ".join(self.modifiers) if self.modifiers else "no modifier"
        return f"{self.cpt} {suffix}".strip()

    def has(self, code: str) -> bool:
        return code in self.modifiers


@dataclass
class Report:
    lines: List[Line] = field(default_factory=list)
    problems: List[str] = field(default_factory=list)

    def claims(self) -> Dict[str, List[Line]]:
        grouped: Dict[str, List[Line]] = defaultdict(list)
        for line in self.lines:
            grouped[line.claim_id or "(no claim id)"].append(line)
        return dict(grouped)

    def counts(self) -> Dict[str, int]:
        counts = Counter()
        for line in self.lines:
            for finding in line.findings:
                counts[finding.severity] += 1
        return dict(counts)

    def by_rule(self) -> List[Tuple[str, str, int]]:
        counts: Counter = Counter()
        severity: Dict[str, str] = {}
        for line in self.lines:
            for finding in line.findings:
                counts[finding.rule] += 1
                severity[finding.rule] = finding.severity
        return sorted(
            ((rule, severity[rule], count) for rule, count in counts.items()),
            key=lambda row: (-row[2], row[0]),
        )

    def clean_lines(self) -> List[Line]:
        return [line for line in self.lines if line.clean]

    def lines_with(self, severity: str) -> List[Line]:
        return [line for line in self.lines if any(f.severity == severity for f in line.findings)]

    def ready(self) -> bool:
        return not self.lines_with(ERROR)

    def sorted_lines(self) -> List[Line]:
        return sorted(
            self.lines,
            key=lambda line: (
                0 if line.errors else (1 if line.warnings else 2),
                -len(line.findings),
                line.claim_id,
                line.cpt,
            ),
        )


def read_rows(path: str) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ClaimError(f"{path} is empty")
        fields = [name.strip().lower() for name in reader.fieldnames]
        missing = [name for name in REQUIRED_COLUMNS if name not in fields]
        if missing:
            raise ClaimError(
                f"{path} is missing column(s): {', '.join(missing)}. "
                f"Needed at least: cpt. Useful: {', '.join(KNOWN_COLUMNS)}"
            )
        rows = []
        for raw in reader:
            row = {}
            for key, value in raw.items():
                if isinstance(value, list):  # a row with more cells than headers
                    value = " ".join(part for part in value if part)
                row[(key or "").strip().lower()] = value or ""
            if not any(value.strip() for value in row.values()):
                continue
            rows.append(row)
        return rows


def _line_rules(line: Line) -> None:
    for code in line.modifiers:
        if not (1 <= len(code) <= 2) or not code.isalnum():
            line.findings.append(Finding(ERROR, "bad_format", f"modifier {code!r} is not a valid modifier"))
        elif not mod.is_known(code):
            line.findings.append(Finding(WARNING, "unknown_modifier", f"modifier {code} is not in the table"))

    if len(line.modifiers) != len(set(line.modifiers)):
        line.findings.append(Finding(ERROR, "duplicate_modifier", "the same modifier appears twice on this line"))

    if len(line.modifiers) > 4:
        line.findings.append(Finding(ERROR, "too_many_modifiers",
                                     f"{len(line.modifiers)} modifiers on one line; four is the usual limit"))

    if line.has("25") and not mod.is_em_code(line.cpt):
        line.findings.append(Finding(
            WARNING, "em_25_on_non_em",
            f"25 belongs on the E/M line, not on {line.cpt}",
        ))

    if line.has("59") and any(line.has(code) for code in mod.X_MODIFIERS):
        line.findings.append(Finding(
            ERROR, "59_with_x",
            "59 and an X modifier say the same thing; payers reject the pair",
        ))

    if line.has("26") and line.has("TC"):
        line.findings.append(Finding(
            ERROR, "both_26_and_tc",
            "26 is professional only and TC is technical only; one line cannot be both",
        ))

    if line.has("LT") and line.has("RT"):
        line.findings.append(Finding(ERROR, "both_lt_and_rt", "LT and RT on one line describe two sides at once"))

    if line.has("50") and (line.has("LT") or line.has("RT")):
        line.findings.append(Finding(WARNING, "bilateral_with_side", "50 already means bilateral; LT or RT is redundant"))

    if line.has("50") and line.has("51"):
        line.findings.append(Finding(WARNING, "bilateral_with_51", "50 and 51 together is a known edit"))

    if line.has("51") and mod.is_add_on(line.cpt):
        line.findings.append(Finding(
            WARNING, "51_on_add_on",
            f"{line.cpt} is an add-on code and is already exempt from multiple procedure reduction",
        ))

    if line.has("76") and line.has("77"):
        line.findings.append(Finding(WARNING, "both_76_and_77", "76 and 77 contradict each other on one line"))


def _claim_rules(lines: Sequence[Line]) -> None:
    procedures = [line for line in lines if not mod.is_em_code(line.cpt)]
    for line in lines:
        if line.has("25") and mod.is_em_code(line.cpt) and not procedures:
            line.findings.append(Finding(
                WARNING, "25_without_procedure",
                "25 says this E/M was separate from a procedure, and the claim has no procedure",
            ))

    seen: Counter = Counter()
    for line in lines:
        key = (line.cpt, tuple(sorted(line.modifiers)))
        seen[key] += 1
    for line in lines:
        key = (line.cpt, tuple(sorted(line.modifiers)))
        if seen[key] > 1:
            line.findings.append(Finding(
                ERROR, "duplicate_line",
                f"{line.cpt} with these modifiers appears {seen[key]} times on this claim",
            ))

    if len(lines) >= 3 and all(line.has("59") or any(line.has(x) for x in mod.X_MODIFIERS) for line in lines):
        for line in lines:
            line.findings.append(Finding(
                WARNING, "59_on_every_line",
                "every line on this claim carries a distinct-service modifier, which payers review closely",
            ))

    seen_codes: Counter = Counter()
    for line in lines:
        if line.has("76") or line.has("77"):
            if seen_codes[line.cpt] == 0:
                line.findings.append(Finding(
                    WARNING, "repeat_without_original",
                    f"{line.cpt} is marked a repeat, but no earlier line on the claim is that code",
                ))
        seen_codes[line.cpt] += 1


def build_report(rows: Sequence[Dict[str, str]]) -> Report:
    report = Report()
    for index, row in enumerate(rows, start=2):
        cpt = (row.get("cpt") or "").strip().upper()
        claim_id = (row.get("claim_id") or "").strip()
        raw = (row.get("modifiers") or "").strip()
        if not cpt:
            report.problems.append(f"row {index}: no CPT code")
            continue
        try:
            units = parse_money(row.get("units", "")) or 1.0
            charge = parse_money(row.get("charge", ""))
        except ValueError as exc:
            report.problems.append(f"row {index} ({claim_id or cpt}): {exc}")
            continue
        line = Line(
            claim_id=claim_id,
            cpt=cpt,
            raw_modifiers=raw,
            modifiers=mod.split_modifiers(raw),
            units=units,
            charge=charge,
            pos=(row.get("pos") or "").strip(),
            row_number=index,
        )
        _line_rules(line)
        report.lines.append(line)

    for _claim, lines in report.claims().items():
        _claim_rules(lines)
    return report
