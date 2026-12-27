# modifiercheck

**The modifier mistakes that turn into denials, caught before the claim leaves.**

Point it at a claim file. It reads every line's modifiers and checks them against each other and against the rest of the claim: 25 on a claim with nothing to be separate from, 59 sitting next to an X modifier, 26 and TC on the same line, LT and RT together, 51 on an add-on, a repeat with no original, five modifiers on one line. Terminal, JSON, CSV, or a single-file dashboard.

Built by **Codifyre AI**. Python 3.9+, standard library only.

---

## Why

Most modifier denials are not judgment calls. They are two codes on the same line that contradict each other, or a modifier doing a job it cannot do alone. A coder catches them by reading carefully at the end of a long day, which is exactly when nobody reads carefully. The rules below are mechanical, so a script should run them first and let the coder spend their attention on the lines that actually need a decision.

## Quickstart

```bash
git clone https://github.com/iamjohnyogesh-bit/codifyre-ai-modifiercheck.git
cd codifyre-ai-modifiercheck

python3 examples/make_example.py
python3 -m modifiercheck examples/claims.csv
```

```
modifiercheck 1.0.0
22 lines on 15 claims: 8 errors, 9 warnings, 8 clean
verdict: fix the errors first

CLM-7012  64483 LT 59 50 51 XS  $420.00
  error   more than four modifiers on one line: 5 modifiers on one line; four is the usual limit
  error   59 and an X modifier on the same line: 59 and an X modifier say the same thing; payers reject the pair
  warning 50 together with LT or RT: 50 already means bilateral; LT or RT is redundant
  warning 50 together with 51: 50 and 51 together is a known edit

CLM-7003  29881 59 XS  $1,450.00
  error   59 and an X modifier on the same line: 59 and an X modifier say the same thing; payers reject the pair

CLM-7004  71046 26 TC  $62.00
  error   professional and technical component on the same line: 26 is professional only and TC is technical only; one line cannot be both

CLM-7005  73562 LT RT  $74.00
  error   left and right on the same line: LT and RT on one line describe two sides at once

CLM-7007  93000 no modifier  $28.00
  error   the same code and modifiers twice on one claim: 93000 with these modifiers appears 2 times on this claim

```

Dashboard, one self-contained file, light by default with a dark toggle:

```bash
python3 -m modifiercheck examples/claims.csv --html report.html
```

Explain one modifier without a file:

```bash
python3 -m modifiercheck --modifier 59
python3 -m modifiercheck --list-modifiers | head -20
```

## The claim file

Only `cpt` is required.

| column | required | meaning |
| --- | --- | --- |
| `cpt` | yes | the procedure code |
| `claim_id` | no | groups lines into claims; without it every line is checked on its own |
| `modifiers` | no | one or several: `25`, `LT,59`, `LT 59` |
| `charge` | no | dollars, for the report only |
| `units` | no | defaults to 1 |
| `pos` | no | place of service, carried through |

## What is checked

| rule | severity | what it means |
| --- | --- | --- |
| `bad_format` | error | a modifier that is not one or two alphanumeric characters |
| `duplicate_modifier` | error | the same modifier twice on one line |
| `too_many_modifiers` | error | more than four on one line |
| `59_with_x` | error | 59 and XE/XS/XP/XU on the same line; they say the same thing |
| `both_26_and_tc` | error | professional and technical component on one line |
| `both_lt_and_rt` | error | left and right on one line |
| `duplicate_line` | error | the same code and modifiers twice on one claim |
| `unknown_modifier` | warning | a modifier that is not in the table |
| `em_25_on_non_em` | warning | 25 on a line that is not an E/M |
| `25_without_procedure` | warning | 25 on a claim with no procedure to be separate from |
| `bilateral_with_side` | warning | 50 together with LT or RT |
| `bilateral_with_51` | warning | 50 together with 51 |
| `51_on_add_on` | warning | 51 on an add-on code, which is already exempt from reduction |
| `both_76_and_77` | warning | 76 and 77 contradict each other on one line |
| `repeat_without_original` | warning | 76 or 77 with no earlier line for the same code |
| `59_on_every_line` | warning | every line of the claim carries a distinct-service modifier |

Errors are the pairs that cannot both be true. Warnings are the ones a payer may accept and a reviewer should see.

## Options

```
modifiercheck CLAIMS.csv
  --format text|json|csv
  --html PATH            also write the dashboard
  --fail-on error|warning|never   exit 1 at this level (default: error)
  --quiet                no stdout (pair with --html)
  --modifier 59          explain one modifier and exit
  --list-modifiers       print the table and exit
  --version
```

Exit codes: `0` fine, `1` findings at the level asked for, `2` bad input.

In a pre-bill pipeline:

```bash
python3 -m modifiercheck claims.csv --fail-on error --quiet --html modifiers.html
```

## What it does not do

This checks the file against itself, not against the payer's policy. It does not know the NCCI edit pairs, the payer's own modifier preferences, or whether the documentation supports the 25. A clean file means the modifiers agree with each other; it does not promise payment, and a warning is a question for a coder, not a verdict. The add-on code list is partial by design and the table holds the common modifiers, not all of them: an unknown code shows up as a warning rather than a guess.

## Layout

```
modifiercheck/
  modifiers.py  the modifier table, E/M families, add-on codes
  check.py      claim lines in, findings out, per line and per claim
  render.py     text, JSON, CSV, single-file HTML dashboard
  cli.py        the command line
tests/          91 tests
examples/       make_example.py writes a claim file with one of each problem
```

## Tests

```bash
python3 -m unittest discover -s tests -t .
```

91 tests: the table and its lookups, modifier splitting, every rule with its severity, the claim-level rules including the duplicate and repeat logic, the report counts and ordering, all three renderers, HTML escaping, and the CLI including each exit code.

## License

MIT, Copyright (c) 2026 Yogesh Ramasubbu.
