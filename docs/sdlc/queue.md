# Queue

Work waiting for the closed loop (spec 14). The owner approves each row before it runs; `intake.py` is the one
writer of this file. Status: new, approved, started: <feature>, blocked: <reason>, done: <feature>, dropped: <reason>.

Last ID: Q-014
| ID | Request | Source | Size | Priority | Status |
|---|---|---|---|---|---|
| Q-001 | Resolve the remaining `oracle.py` tickets from 2026-11-22-m-oracle-tickets (duplicate section parsers, cuts duplicated from `scope.py`, double spec parse, cited criteria mismatch, numstat cost, brief from first story only). | todo:4ba8bdb518 | L | low (Mostly cleanup and duplication across several modules; also touches `contracts.py`, which is an upstream package) | done: 2026-12-17-l-q1-oracle-leftovers |
| Q-002 | Fix the open leak scan and masker tickets from 2026-11-22-m-leak-scan-limits, starting with the leaks (SR1-5, SR1-6, SR1-7, SR4-3) before the over-refusals. | todo:bae03c5ee6 | L | high (A missed mask can leak into a public draft (C6 in docs/sdlc/plan.md, high risk); security changes need anh's decision) | new |
| Q-003 | Fix the remaining Part 3/5 tickets from 2026-11-22-m-replay-departure-tickets, starting with a `\` or drive letter in a drafts folder part escaping `~/.bug-hunter` on Windows. | todo:139843e48e | L | high (Includes a path escape on Windows (C5 in plan.md, high risk); the rest is cleanup) | new |
| Q-004 | Move `post._create_temp` into a shared module and use it in `findings.py` and `secrets_scan.py`, so they stop hanging on a locked folder on Windows with Python 3.12. | todo:fca363cbdf | M | high (Real hang users hit on Windows with Python 3.12) | new |
| Q-005 | Make `build_fake_gh` in `tests/conftest.py` work with Homebrew's framework Python on macOS so the four `tests/test_post.py` tests pass. | todo:c24f5b805d | S | normal (Tests fail on the dev machine, not a user bug) | new |
| Q-006 | Share one Windows read-only removal helper between `throwaway.py` and `scratch.py`. | todo:3d2ca6986e | S | low (Removes duplicated code, no behavior change) | new |
| Q-007 | Add a Windows-run test for `throwaway.py`'s `_rmtree`, including a WinError 32 sharing violation case. | todo:b37f20a386 | S | low (Test coverage; add the retry only if CI ever shows WinError 32) | new |
| Q-008 | Handle the open `isolate.py` review tickets from 2026-11-22-m-isolate-followups, mainly switching to an allowlist of environment variables that pass through. | todo:b90545a204 | L | high (Security: secrets with new name shapes still reach the target; the allowlist needs a design and anh's decision) | new |
| Q-009 | Improve how well `/hunt` finds bugs following the plan in docs/sdlc/todo.md, starting with the paid benchmark baseline run. | todo:4568946cd5 | L | normal (A large, multi-step quality goal; the baseline run costs about $80, so anh needs to OK the spend first) | new |
| Q-010 | Build part 3 of the `/audit` deploy-safety plan: live `/audit --target` that proves code findings and probes dev/UAT (never production) through `live_proxy.py`; parts 1 and 2 are already done. | todo:bf24e47ed7 | L | normal (Planned feature; needs design and touches outside targets) | new |
| Q-011 | Close the remaining `/audit` verdict follow-ups, round 2: seal this run's own `$RUN` files (SEC-3) first, then single-branch clones and the listed test gaps. | todo:db0fe1de3c | M | high (Includes security ticket SEC-3) | new |
| Q-012 | Fix the open `bench/bench.py` review tickets from 2026-12-01-l-hunt-benchmark (comment check, scoring and result-folder race, report gaps, dirty-tree commit, timeout wait, git-prompt test). | todo:e4307a3e0b | M | low (Internal benchmark tool cleanup) | new |
| Q-013 | Make `tests/test_live_proxy.py::test_budget_and_rate` reliable by checking its 6 threads have finished before the 7th request expects 429. | todo:e9f53365ac | S | normal (Flaky test breaks full runs) | new |
| Q-014 | Resolve the remaining oracle.py tickets from 2026-11-22-m-oracle-tickets that Q-001 didn't cover, then tick the todo once 2026-12-17-l-q1-oracle-leftovers lands. | todo:7b4bfa60fa | S | low (Code cleanup; overlaps T-010, which is in Review) | new |
