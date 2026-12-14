# 2026-12-14-s-git-stderr-remote
Status: done
Process: 3
Track: S   (footprint: 5 files)
Risk: high
Top model: opus
Base: e7476de
Owner: tammai.it@gmail.com
Tool: claude-code
Verified: e7476de tree 82664499f775d2e0f79037f38e30a04657e87756
Current: Stage 4 – Ship

## Tasks
1. **Mask remotes in git's error line through one drafts helper** — AC-001, AC-002
   - Files: `scripts/drafts.py`, `scripts/oracle.py`, `scripts/throwaway.py`, `tests/test_oracle_review.py`, `tests/test_throwaway.py`

## Public Surface
- none

## Test lock
- `tests/test_oracle_review.py` sha256:69c8cfcc914acdcb757c85775c11ccff91cce010cbaab834ffc04fba9477f57d
- `tests/test_throwaway.py` sha256:2a16029e719298d9a173a25df3f93f63a6afbb8d066784b199948b5a40938d91

## Gate log
- 2026-12-14 Stage 1: pass
- 2026-12-14 Stage 2: pass — security r1 FAIL (SEC-1, SEC-2 fixed), r2 PASS

## Deviations
- 2026-12-14 test-change tests/test_oracle_review.py What: AC-001 runs five promisor URLs (a quote in the path, a quote in the token, two git:// hosts). Why: security review r1 SEC-1 and SEC-2.
- 2026-12-14 test-change tests/test_throwaway.py What: AC-002 adds a git:// origin whose host git prints bare. Why: security review r1 SEC-2.
- 2026-12-14 scripts/drafts.py What: _git_error masks all from the first quote and the configured remotes' hosts; callers pass git config --get-regexp REMOTE_CONFIG. Why: security review r1 SEC-1 (quote pairing) and SEC-2 (bare git:// hosts). Effect: a REMOTE_CONFIG constant shared by oracle.py and throwaway.py; one more git config call on a failure path only.
- 2026-12-14 test-change tests/test_oracle_review.py What: AC-001 adds a percent-encoded git:// host. Why: security review r2 SEC-R2-1 (git prints the host decoded).

## Open questions
-
