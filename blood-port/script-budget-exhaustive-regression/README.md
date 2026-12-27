# Exhaustive regression for the existing script budget API

Review of Grok PR #20 (script budget allowance) and portable verifier #23
found the same bounded floor division already implemented by main's
`kaspa.script_budget.covering_budget`. Preserve the stronger test, rather
than introducing a second runtime implementation. The test compares every
representable u16 budget's first and last represented unit, the preceding
unit, and out-of-range values. 196,609 exact boundary assertions in 17
new tests. It executes the actual existing API, not Grok's parallel copy.
Existing prior frozen stage and all implementation bytes are unchanged.

Reproduce with the verified Blood0.0.22 compiler and prior public source
corpus from the pinned v2.3.0 reference:

    BLOOD=/validated/blood bash test.sh /path/to/BLOOD-KASPA/blood-port /new/private/scratch

Independent Astra worker: 25/25 VM and 25/25 native release (8 existing +17
new). Two original nonfatal lint advisories were reproduced, no new
findings. PR #23's independent portable verifier additionally reproduced
2 Python tests and 5/5 VM/native tests, exhaustive 65,536-budget oracle.
No current transaction/script admission or network activity follows from
this arithmetic regression. None of the original contributor branches was
modified.

Root fresh isolated reproduction: check pass, 25/25 VM and 25/25 native release; both inherited lint advisories unchanged.
