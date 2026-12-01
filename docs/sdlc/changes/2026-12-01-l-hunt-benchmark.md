# A scoring benchmark for /hunt and /audit

## Why

Request (C2 from docs/sdlc/plan.md; `/hunt` improvement step 1 in docs/sdlc/todo.md): "Scoring benchmark: 2–3 pinned repos per stack, about 10 planted bugs each with no hints in comments; score how many it finds, how many kept drafts are wrong, how often the verifier passes a bad draft, and cost per real bug. Run before and after each change." And, from the plan: "Plant a few security bugs too, so it also scores `/audit`."

What it's for: the 19 B0 runs in `knowledge/runs/` measured only that kept drafts reproduce. Nobody knows how many bugs `/hunt` misses, how many kept drafts are wrong, or whether a change to a prompt or the verifier makes it better or worse. Every later step of the `/hunt` plan (a stricter verifier, more bugs per run, keeping offline proofs, an honest cost preview) needs a number to move. It serves the owner, who decides whether a change to bug-hunter ships. It also feeds the PRD's success measures ([prd.md › Success measures](../prd.md)): "at least 90% of drafts reproduce", and finding most known bugs.

## Decisions

### Questions settled during Define (each `[recommended]`; the approval can change any of them)

- **Which stacks and how many cases** `[recommended]`: start with the three stacks B0 already ran (Python CLI/library, Node/TS, Go), 2 repos each, so 6 `/hunt` cases with 10 planted bugs each (60 in all). Add 2 `/audit` cases in small web apps (one Python, one Node), with 5 planted security bugs each. The other edge-input stacks (Rust, JVM, Ruby, PHP, web UI, live HTTP) come later as cases are added. All ten stacks at 2–3 repos each would be 20–30 cases at about $4 each, every run.
- **Cost per run** `[recommended]`: about $4 per `/hunt` case (B0's `--max 1` run cost $1.78; cases run `--max 2`), $5 per `/audit` case, and cents per bad draft. A full run is about $40, and a quick run (one `/hunt` case per stack) about $12. A run prints its estimate and waits for a yes unless given `--yes`.
- **Noise** `[recommended]`: model runs vary, so `report` shows each case's runs side by side, and a comparison says "within noise" when the two sides' ranges overlap. The default is 1 run per case; comparing a change uses `--runs 2`.
- **Second repo per stack** `[recommended]`: the builder's call within these rules. A permissive licence, not archived, existing tests, and the hunted paths under about 15k lines. Reuse the B0 repos as the first repo of each stack: python-markdown2, json-server and godotenv for `/hunt`; realworld and flaskr for `/audit`.

### Approaches considered

1. **Real open-source repos pinned at a commit, with bugs planted by a patch** (chosen). Real code is what `/hunt` will meet. Only the patch and the bug list are stored here; the repo is fetched at its commit. The cost: authoring 70 believable bugs takes time, and an unplanted real bug can show up (handled by labels, below).
2. Small synthetic repos written for the benchmark. Fully controlled and offline, but they don't look like real code: hunters may find bugs in toy repos easily, and the score wouldn't carry over. Ruled out as the main suite. A tiny synthetic case is still used for the tool's own offline tests.
3. Real bugs fixed in a repo's history (check out the commit before the fix; the fix commit is the answer). No planting needed, and the bugs are real. But there are few per repo, and the model may remember well-known public fixes, so the score would measure memory. Ruled out as the main suite. Proposal, dropped unless kept: a later case at tammai/sdlc's pre-fix commit for the PRD's "12 known bugs" measure.

### The chosen design

**Layout** (all in this repo, under `bench/`; nothing under `scripts/`, so `/hunt` and `/audit` don't change):
- `bench/cases/<case>/case.json`: `id`, `tool` (`hunt` or `audit`), `stack`, `repo` (clone URL), `commit` (full sha), `paths` and `max` (the `/hunt` or `/audit` arguments), `budget` (tokens, for `/hunt --budget`), and `planted`: a list of `{id, kind: bug|security, file, function, lines: [first, last], summary}`. `lines` are in the planted tree.
- `bench/cases/<case>/plant.patch`: a unified diff against `commit`, applied with `git apply`.
- `bench/cases/<case>/bad-drafts/*.md`: drafts in `/hunt`'s format for bugs that aren't there: a claim the code doesn't show, output the steps don't produce, a cited line that doesn't hold the quoted code. Five per `/hunt` stack. Each `/hunt` stack keeps them in its first case.
- `bench/labels/<case>.json`: the owner's verdict on kept drafts that match no planted bug, keyed by root-cause file and function: `real` (a bug that was already in the upstream code) or `wrong`, with a one-line note.
- `bench/results/<date>-<bug-hunter short sha>/`: one folder per run, committed, holding `run.json` (what happened), `result.json` and `result.md` (the score) and each case's drafts or findings under `<case>/<run>/found/`. It is built in a hidden folder of its own (`.<date>-<sha>-<random>.partial`, git-ignored) and renamed when every case has run, before scoring, so a killed run leaves no result folder, two runs never share one, and a run whose scoring fails is kept, visible, for `bench.py score`.
- `bench/bench.py`: standard library only, Python 3.12, with subcommands `check`, `prepare`, `run`, `score` and `report`.
- `bench/README.md`: how to run it, what it costs, how to add a case and how to label.

**No hints:** `check` refuses a patch that adds a comment line in the file's language (`#`, `//`, `/*`, `*`), a patch that touches a test or fixture file (the test and fixture folders and file names `scope.py` already knows from `scripts/stacks.json`), and a planted entry whose `lines` aren't inside one of the patch's added hunks. `prepare` makes a fresh git repo with one commit of the planted tree: no upstream history, no remote, author `bench`, in a folder named `<repo name>-<6 random hex>`. The git log, the known-issues list and the path give nothing away.

**Planted bugs keep the repo's own tests green** (builder's-check Q2, my call): a shipped bug passes CI, and a failing test would point straight at it. `case.json` names the repo's `test` command, and whoever writes a case runs it on the planted tree. `bench/README.md` says so. `check` doesn't run it, because it would need the network and the stack's toolchain.

**Isolation, without moving `HOME`** (builder's-check Q1, answered by the code): `claude` keeps the owner's login, settings and installed runtimes. `drafts.py` names a repo with no remote by its folder, `~/.bug-hunter/local/<folder name>/`, so the random suffix gives every run its own fresh drafts folder, audit folder and known list. No earlier run's findings reach a hunter, and the owner's own folders are never read or written. After a case, `run` copies that folder's drafts or findings into the run folder and removes the `~/.bug-hunter/local/<folder name>/` it created, and nothing else. Prepared repos live outside this repo (`~/.bug-hunter-bench/` by default, or `--work <dir>`), and are removed after the case unless `--keep`.

**Running:** `run` prepares each case, then runs `claude -p --plugin-dir <this repo> --model <model> --output-format json` from the prepared repo (`--model` defaults to `opus`, as in B0):
- `/hunt <paths> --max <max> --yes --budget <budget> --cost-log <run>/cost.jsonl`, then resumes the session with "Save all", so the kept drafts land in the run's drafts folder through `/hunt`'s own save step and its `drafts.py check` (builder's-check Q5: B0 resumed headless sessions the same way);
- `/audit <paths> --max <max>`, resumed with "yes, offline" after its preview, which answers both its go-ahead and its osv-scanner online-or-offline question.
For bad drafts it starts one `repro-verifier` per draft (a `claude -p` prompt naming the agent and the draft) and reads its `VERDICT:` line. It records the model, the `claude --version`, bug-hunter's commit and `total_cost_usd` from each JSON result. A `claude` call that fails or times out marks the case `failed` with its one-line reason, and the case is left out of the totals, never scored as 0.

**Scoring:**
- A kept draft matches planted bug P when its `## Root cause` names P's file, and either a line range overlapping P's `lines` by up to 5 lines or P's function. Each draft matches at most one planted bug (the closest); several drafts on one planted bug count as one found bug.
- **Found:** planted bugs of the tool's kind matched (`bug` for `/hunt`, `security` for `/audit`), as a count and a share.
- **Wrong kept drafts:** unmatched drafts that the labels call `wrong`. Unlabeled ones are listed as "to triage", with their root cause, and counted neither way, so a missing label never flatters or hurts the score. Drafts labeled `real` count as real bugs.
- **Verifier false passes:** bad drafts the verifier said `REPRODUCES`, out of the bad drafts run.
- **Cost:** USD and processed tokens per case and in total; **cost per real bug** is USD divided by (found + labeled real), or `none` when that is 0.
- `/audit` cases read the run's numbered findings (`NN.md` in the audit folder). A finding matches when any `path:line` it cites falls in a planted security bug's file within ±5 lines of its `lines`.
- **What a planted security bug is** (builder's-check Q4, my call): a flaw in the code that an auditor can trace from source to sink, such as injection, path traversal, a missing authorization check, an open redirect or an unsafe deserialization. No committed secrets and no vulnerable dependency pins: those are found by `secrets_scan.py` and osv-scanner, and they test tools, not the agents.

**Report:** `report <result>` prints a table per case (found, wrong, to triage, verifier false passes, USD, cost per real bug), with totals. `report <before> <after>` adds the change per case and says "within noise" where the run ranges overlap. When the two results differ in model, `claude` version or case set, it prints a "not comparable" line naming the difference above the table (builder's-check Q6, my call).

**Labels after the first run** (builder's-check Q7, my call): the first `knowledge/runs/` record goes out with its "to triage" list open. The owner labels later, and `report` re-reads the labels, so the numbers improve without another paid run.

### Who writes the planted bugs (owner's answer, 2026-12-01)

Claude writes each case's bug list, patch and bad drafts, and the owner reviews them before they are committed: one summary per case (each bug's file, function and one-line summary), so the owner can catch giveaways and bugs that lean toward what Claude finds easily. Some bias remains; before/after comparisons are what the benchmark is for, and they hold up under it.

Review (2026-12-01): the owner had two entries replaced: flaskr's `SESSION_COOKIE_HTTPONLY=False` (a config flag, not a source-to-sink flaw, and a giveaway) and qs-10 (a root filter returning undefined: debatable, a hunter could fairly call it by design). Four other flagged entries were kept: flaskr's `>` author check, realworld's SQL injection that also drops two count filters, godotenv b09 and b10 sitting within 5 lines of each other, and go-cast b02's `int64(uint8(s))`. realworld's `auth.service` suite fails on Node 26 at the pinned commit itself (`jsonwebtoken` uses the removed `SlowBuffer`); Node 20 or 22 runs it.

### Calls made in Define (left to the builder within these lines)

- The ±5-line overlap, five bad drafts per stack and `--runs 2` for comparisons are starting values, kept in `bench.py` as constants.
- The exact `claude -p` permission flags follow the B0 run records (`--permission-mode auto`). The builder checks them against the installed `claude --help`.
- Which bugs to plant: realistic one- or two-line slips a maintainer could make (off-by-one, a wrong default, a lost error, a missed edge input from the stack's edge-input list), each provable with a command and its output, as `/hunt`'s bug bar requires ([prd.md › Constraints](../prd.md)).

## Acceptance criteria

- AC-001: `bench.py check` passes a valid case and refuses, one line per problem and exit 1: a patch line that adds a comment; a patch that touches a test or fixture file; a planted entry outside the patch's added lines; a planted entry missing a field or with a `kind` other than `bug` or `security`; a `commit` that isn't a full sha.
- AC-002: `bench.py prepare <case>` produces a git repo with exactly one commit, no remote and no upstream history, holding the pinned commit's tree with the patch applied, in a folder named `<repo name>-<6 hex>` outside this repo. A patch that doesn't apply, or a commit that can't be fetched, ends with a one-line `error:` and no folder left behind.
- AC-003: `bench.py score` matches a draft to a planted bug by root-cause file plus overlapping lines (±5) or function name; a draft matches at most one planted bug, and two drafts on one planted bug count as one found.
- AC-004: the score counts found planted bugs of the tool's kind only (`bug` for `/hunt`, `security` for `/audit`), counts labeled `wrong` drafts as wrong, and counts as real both labeled `real` drafts and drafts matching a planted bug of the other kind (a security bug `/hunt` found is a real bug, just not the one it's scored on), and lists unlabeled unmatched drafts as "to triage" without counting them either way.
- AC-005: the score reports verifier false passes as the bad drafts whose verdict is `REPRODUCES`, out of those run.
- AC-006: the score reports USD and processed tokens per case and in total, and cost per real bug as USD / (found + real, as AC-004 counts it), or `none` when that is 0.
- AC-007: `bench.py report <a> <b>` prints, per case and in total, both values and their change, and says "within noise" when the two sides' run ranges overlap. When the results differ in model, `claude` version or case set, it prints "not comparable" naming the difference.
- AC-008: `bench.py run` calls `claude -p --model <model>` with the case's `/hunt` or `/audit` arguments from the prepared repo, and writes a scored result recording the model, the `claude` version and bug-hunter's commit (shown with a fake `claude` on `PATH`). It reads the case's drafts or findings from `~/.bug-hunter/local/<prepared folder name>/`, copies them into the run folder, and then removes that folder and no other.
- AC-009: a `claude` call that fails or times out marks that case `failed` with a one-line reason, leaves it out of the totals, and the run goes on with the next case; no traceback reaches the user.
- AC-010: every committed case passes `check`, and the set holds 6 `/hunt` cases (2 per stack for Python, Node/TS and Go) with at least 10 planted `bug` entries each, 2 `/audit` cases with at least 5 `security` entries each, and at least 5 bad drafts per `/hunt` stack.

## Acceptance tests

| AC | Test | Run |
|---|---|---|
| AC-001 | tests/test_bench.py › test_check_refuses_hints_and_malformed_cases | `uv run pytest tests/test_bench.py -k test_check_refuses_hints_and_malformed_cases` |
| AC-002 | tests/test_bench.py › test_prepare_makes_a_one_commit_repo_without_history | `uv run pytest tests/test_bench.py -k test_prepare_makes_a_one_commit_repo_without_history` |
| AC-003 | tests/test_bench.py › test_score_matches_drafts_to_planted_bugs | `uv run pytest tests/test_bench.py -k test_score_matches_drafts_to_planted_bugs` |
| AC-004 | tests/test_bench.py › test_score_counts_kind_labels_and_triage | `uv run pytest tests/test_bench.py -k test_score_counts_kind_labels_and_triage` |
| AC-005 | tests/test_bench.py › test_score_counts_verifier_false_passes | `uv run pytest tests/test_bench.py -k test_score_counts_verifier_false_passes` |
| AC-006 | tests/test_bench.py › test_score_reports_cost_per_real_bug | `uv run pytest tests/test_bench.py -k test_score_reports_cost_per_real_bug` |
| AC-007 | tests/test_bench.py › test_report_compares_two_results | `uv run pytest tests/test_bench.py -k test_report_compares_two_results` |
| AC-008 | tests/test_bench.py › test_run_calls_claude_and_writes_a_scored_result | `uv run pytest tests/test_bench.py -k test_run_calls_claude_and_writes_a_scored_result` |
| AC-009 | tests/test_bench.py › test_run_marks_a_failed_case_and_goes_on | `uv run pytest tests/test_bench.py -k test_run_marks_a_failed_case_and_goes_on` |
| AC-010 | tests/test_bench.py › test_committed_cases_pass_check_and_cover_the_suite | `uv run pytest tests/test_bench.py -k test_committed_cases_pass_check_and_cover_the_suite` |

## Must never break

- `/hunt`, `/audit` and every script under `scripts/` behave exactly as before: the benchmark only calls them.
- A benchmark run touches only the `~/.bug-hunter/local/<prepared folder name>/` folders it created, never another folder under `~/.bug-hunter`. It never files or posts anything and never reads the owner's open issues.
- The test suite stays offline and free: no test calls the real `claude` or fetches from the network.

## Failure modes

- A `claude` call fails, times out or hits its budget part way → AC-009.
- A pinned commit disappears upstream, or the patch stops applying → AC-002 (one-line error, no half-made folder).
- An interrupted run leaves a partial result: the result file is written once, at the end, atomically, so a killed run leaves no result rather than a wrong one. Must-never-break, alongside AC-008.
- A planted bug drifts from its `lines` when its patch is edited → AC-001 (`check` ties every planted entry to the patch's added lines).
- Untrusted input: the target repos' code runs only inside `/hunt`'s own throwaway copies, as today. `bench.py` passes case values to `git` and `claude` as argument lists, never through a shell.

## Out of scope

- Changing `/hunt`, `/audit` or the agents. Steps 2–5 of the `/hunt` plan use this benchmark; they are their own changes.
- Stacks beyond Python, Node/TS and Go; live-target (`--target`) and browser-mode cases.
- Running the benchmark in CI: it costs money and needs a logged-in `claude`.
- The first paid baseline run (planned as a manual criterion): the owner chose on 2026-12-01 to ship the tooling and cases first and make the run its own follow-up (`docs/sdlc/todo.md`, `docs/sdlc/plan.md`), so this PR spends nothing and doesn't wait on a long run.
- A case at tammai/sdlc's pre-fix commit for the PRD's "12 known bugs" measure: a proposal, dropped unless kept.
- Filing drafts upstream (step 6 of the `/hunt` plan): the owner's.

## Review

**What fired:** the code review (`sdlc:code-reviewer` on opus), because the track is L; chosen by the agent without asking, as L allows. Security didn't fire: risk is low, no path is in `areas.sensitive` or `areas.migrations`, and case values reach `git` and `claude` as argument lists. UI didn't fire.

**Round 1: FAIL** (4 high, 9 medium bugs, lows). Fixed test first in `tests/test_bench_review.py`:
- H1 qualified function names never matched: names now compare exactly, or by one unambiguous dotted suffix.
- H2 `result.md` written in place, nothing synced: every result file goes through one synced, atomic write.
- H3 loaded JSON trusted after a presence check: case, run, label and result data are typed, with one-line errors and a last-resort catch.
- H4 other-kind matches counted as real against AC-004/AC-006: the code was kept and the criteria amended (accepted by the owner at the trust-anchor question).
- M1 Ctrl-C orphaned `claude` (process group killed); M2 a run without a session id, or an `/audit` without `REPORT.md`, now fails; M3 the verifier gets `scope.py`'s installs; M4 the draft is fenced longer than its own fences; M5 more root-cause spellings; M6 report totals leave out failed cases; M7 `--quick` prefers the case with bad drafts; M8 the comment check fails closed; M9 git never prompts and times out; M10 repo and paths are checked; L1 layout amended; L2 runs built under a hidden name; L4 `ProcessLookupError`; L6 lenient verdict line.

**Round 2: FAIL** on two highs the round 1 fixes added: N1 the table-driven comment check dropped the `*` block-comment rule; N2 a scoring failure after a paid run hid the run, and the next same-day run deleted it. At the review cap the owner chose one more fix round. Fixed test first: the comment check reads each hunk's context (star lines, prose inside an existing block comment or docstring, `r"""`); each run has its own folder, renamed before scoring, named in the error when scoring fails, with labels checked before spending; also M-a (a hunt that never ran fails), M-b (installs worked out before spending), M-c (totals add each case's mean), L-a (a case's id must be its folder), L-c (`.gitignore` covers partial runs).

**Round 3: PASS.** Its two bugs were fixed test first and closed by verify: C-2 (the scanner read `/*` inside strings and a closing `"""` as openers) and L-3 (a total with no comparable case said "within noise"). L-4 got a README sentence.

**Tickets** (in `docs/sdlc/todo.md`): r3 C-1, L-1, L-2; r2 L-b, L-d, two rare M5 spellings; r1 L3, L5, L7 and the M9 test.

**Drift and manual checks:** every drift line is in `## Deviations` (the `bench.py` functions are a script's, not public surface; the case files under task 3's folder; task 4 moved out). No `manual` criterion is left: the paid run (once AC-011) is follow-up C2b. A full run failed twice on `tests/test_live_proxy.py::test_budget_and_rate`, a timing race in code this change doesn't touch; it passes alone and on rerun, and is ticketed.

**Learn:** two recurring defects filed in `docs/sdlc/recurring-defects.md`: a check rewritten into a table that drops an old rule, and a run folder named only from date and commit that the next run deletes.
