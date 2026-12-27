"""Write the sample claim file used in the README.

Each problem on the file is deliberate, and the clean lines are there so the
report has something to leave alone.

    python3 examples/make_example.py
"""

from __future__ import annotations

import csv
import pathlib

HERE = pathlib.Path(__file__).resolve().parent

# claim_id, cpt, modifiers, units, charge, pos
ROWS = [
    # a clean office visit with a procedure, 25 doing its job
    ("CLM-7001", "99213", "25", 1, "145.00", "11"),
    ("CLM-7001", "20610", "LT", 1, "82.00", "11"),
    # 25 on the procedure line instead of the E/M line
    ("CLM-7002", "99214", "", 1, "190.00", "11"),
    ("CLM-7002", "20610", "25,RT", 1, "82.00", "11"),
    # 59 and an X modifier on the same line
    ("CLM-7003", "29881", "59,XS", 1, "1,450.00", "24"),
    ("CLM-7003", "29880", "59", 1, "1,320.00", "24"),
    # professional and technical component on one line
    ("CLM-7004", "71046", "26,TC", 1, "62.00", "22"),
    # left and right on one line
    ("CLM-7005", "73562", "LT,RT", 1, "74.00", "22"),
    # 51 on an add-on code
    ("CLM-7006", "27447", "51", 1, "1,980.00", "24"),
    ("CLM-7006", "27446", "51", 1, "1,760.00", "24"),
    # the same line twice
    ("CLM-7007", "93000", "", 1, "28.00", "11"),
    ("CLM-7007", "93000", "", 1, "28.00", "11"),
    # a repeat marked with no original on the claim
    ("CLM-7008", "97110", "76", 1, "48.00", "11"),
    # 25 on a claim with nothing to be separate from
    ("CLM-7009", "99215", "25", 1, "210.00", "11"),
    # a modifier that does not exist, and one with the wrong shape
    ("CLM-7010", "99203", "ZZ", 1, "118.00", "11"),
    ("CLM-7011", "99204", "123", 1, "176.00", "11"),
    # five modifiers on one line
    ("CLM-7012", "64483", "LT,59,50,51,XS", 1, "420.00", "24"),
    # a clean radiology line with the professional component
    ("CLM-7013", "71046", "26", 1, "62.00", "22"),
    # a clean bilateral line
    ("CLM-7014", "69210", "50", 1, "95.00", "11"),
    # 59 on every line of the claim
    ("CLM-7015", "29881", "59", 1, "1,450.00", "24"),
    ("CLM-7015", "29880", "59", 1, "1,320.00", "24"),
    ("CLM-7015", "29876", "59", 1, "1,180.00", "24"),
]


def main() -> None:
    path = HERE / "claims.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["claim_id", "cpt", "modifiers", "units", "charge", "pos"])
        for claim_id, cpt, modifiers, units, charge, pos in ROWS:
            writer.writerow([claim_id, cpt, modifiers, units, charge, pos])
    print(f"wrote {path} ({len(ROWS)} lines on {len({row[0] for row in ROWS})} claims)")


if __name__ == "__main__":
    main()
