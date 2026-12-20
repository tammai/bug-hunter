# 2026-12-20-s-short-zero-context
Status: done
Process: 3
Track: S   (footprint: 2 files)
Risk: high
Top model: opus
Base: c7bbd39
Owner: tammai.it@gmail.com
Tool: claude-code
Verified: c7bbd39 tree 513204148d5616538e8928b62b73dae6ca5b7581
Current: Stage 4 – Ship

## Tasks
1. **Short zero form not after a bracket, comma or letter** — AC-001
   - Files: `scripts/drafts.py`, `tests/test_short_zero_context.py`

## Public Surface
- none

## Test lock
- `tests/test_short_zero_context.py` sha256:4826684f896ed60ca89e4855514bc911636f6f428b665fb820baeabdeb22739e

## Gate log
- 2026-12-20 Stage 1: pass
- 2026-12-20 Stage 2: pass — security r1 FAIL fixed, r2 PASS

## Deviations
- 2026-12-20 scripts/drafts.py What: the code was written before the state file; the red step ran with --at origin/main. Why: the test was watched to fail on origin/main first, then the code written in the same turn as the record. Effect: none on the tests.
- 2026-12-20 test-change tests/test_short_zero_context.py What: the still-masked guard adds letters re.I folds into ASCII (Kelvin sign, long s, dotted and dotless i) and one-letter escapes (\n, \t, \r). Why: security r1 SEC-1 and SEC-2.
- 2026-12-20 test-change tests/test_short_zero_context.py What: the still-masked guard adds HTML entities without their semicolon and terminal codes ending in a letter, [ or {. Why: security r2 SEC2-1 and SEC2-2 (medium, local), fixed without another round.

## Open questions
-
