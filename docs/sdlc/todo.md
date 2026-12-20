# Todo

## Open

- [ ] Leak scan, masker and proxy tickets from the review of docs/sdlc/changes/2026-12-20-l-q21-leak-masker-tickets.md (its Review, Tickets): 2026-12-20-l-q21-leak-masker-tickets (2026-12-20)
  - escapes mixed across layers split the masker from the leak scan: `\u002520127.1:5000` is refused but not masked, `=2520127.1:5000` is caught by neither (C1-10);
  - still over-refused for an account whose login is its upper-cased name: `${X_AUTH#* }`, `${#X_AUTH}`, `${!X_AUTH}`, `${X_AUTH%%x}` (C1-9);
  - unconfirmed: a target at `0127.0.0.1` is masked only as written, never as `87.0.0.1` (SEC-6); `secrets_scan._read` would follow a `..` or absolute part in a crafted name from `.git/index` (SEC-7).
- [ ] Masker tickets from the review of docs/sdlc/changes/2026-12-20-s-short-zero-context.md (its Review): 2026-12-20-s-short-zero-context (2026-12-20)
  - a terminal code with more than 16 parameter characters or an intermediate byte before a short zero form is shown by the masker but refused by the scan (SEC2-2's residual: fixed-width lookbehinds can't reach it);
  - an HTML entity without `;` that ends in a digit (`&sup20:5000`, `&frac120:5000`) is shown but refused, for the `127.1` forms too; the fix belongs in `SHORT_START` (SEC2-3, before this change);
  - decision: the hex spelling `0x0:5000` of 0.0.0.0 is no longer masked; hex spellings were never covered as a class (SEC-3).
- [ ] Leak scan tickets from the review of docs/sdlc/changes/2026-12-20-s-set-line-login-value.md (its Review): 2026-12-20-s-set-line-login-value (2026-12-20)
  - `_holds_login`'s edges (`(?<![\w-])`) are Unicode, so a letter of another script glued to a word login hides it outside the Set line (`密码sunflower`) (SEC-2's class in code the change didn't touch);
  - decisions: on the Set line, `-` or `_` beside the value joins it (`MEMBER_AUTH-sunflower`, `value_sunflower`) (SEC-3); a word login that is also a word of the documented line (`session=normal`, `header`) refuses that line (SEC-6);
  - the value on the line after the Set line, or after a raw U+2028, passes (SEC-4); fullwidth letters (SEC-5) and a value split by a zero-width character (SEC2-3) pass anywhere: the scan has no NFKC or zero-width step.
- [ ] `oracle.py` tickets left by 2026-11-22-m-oracle-tickets that Q-001 didn't ask for (the cited criteria, the double spec parse, three of the four section parsers, the cuts, the numstat cost and the first-story brief are done in 2026-12-17-l-q1-oracle-leftovers; `contracts._section` stays, vendored): 2026-11-22-m-oracle-tickets (2026-11-22)
  - `_repo_path` beside `scope._relative` (not equivalent: `_relative` resolves absolute paths and maps `docs_dir: "."` to the default);
  - the install warnings repeated from `scope._main`;
- [ ] Oracle review tickets, from docs/sdlc/changes/2026-12-17-l-q1-oracle-leftovers.md: 2026-12-17-l-q1-oracle-leftovers (2026-12-18)
  - R3-1 (unconfirmed): `oracle._identity` keys stories by `(st_dev, st_ino)`, so a file system that reports `st_ino == 0` (some Windows and network ones) folds every story into the first; fall back to the path when `st_ino` is 0;
  - `drafts.sections` splits with `splitlines()` but `finding_v1._headings` with `split("\n")`, so a `\r` or `\x0b` line break can leave a section `render` can't place (now a `BadDraft`, not a traceback);
- [ ] Leak scan and masker tickets from the review of docs/sdlc/changes/2026-12-20-m-q22-leak-scan-review-tickets.md (its Review, Tickets): 2026-12-20-m-q22-leak-scan-review-tickets (2026-12-20)
  - a quote or angle bracket before `@` after a link's port still routes: `\"@`, `\u0022@`, `\u003c@`, `\u003e@`, as the literal `"@` does on main (SR1-2, SR3-3, C3-4);
  - decision: a `%` or backslash escape later in the same authority run (`http://localhost:5000\t95%`) leaves a link masked, not routed (C3-3); with SR1-4, the masker's `//ref` fallback also masks prose for a plain-name target with a port (SR4-2);
  - the cookie warning prints a minted account's name, as the password one does (SR2-5); a short secret in a non-session cookie or a non-Cookie header gets no warning (C1-4); the cookie position counts only `name=value` pairs, and two Cookie headers can share one warning (C2-4).
- [x] Leak scan and masker tickets from the review of docs/sdlc/changes/2026-12-19-m-q16-leak-scan-residuals.md (its Review, Tickets): 2026-12-19-m-q16-leak-scan-residuals (2026-12-19); done in 2026-12-20-m-q22-leak-scan-review-tickets (2026-12-20), SR1-4 left for anh to decide
  - escaped links: a JSON or JS escape right after the host (`\u003b@evil.test`, `\x40`) passes the userinfo and non-ASCII guards (SR1-3); a JSON-escaped `@` in `at()`'s userinfo hides a dotless target from the masker (C2-2, unconfirmed);
  - decision: protocol-relative routing rewrites `//ref` in comments and prose for a dotless or default-port loopback target (SR1-4, unconfirmed);
  - a closed IPv6 spelling with the target's own port masks as `<target>:5000` (SR1-5, C2-3, SR2-2); a quoted 4–5 character cookie value echoed with its quotes isn't masked (SR2-1); `_holds_login` reads cookie names with its own split (C2-4); no test of a seven-group spelling ending in `::` (SR2-3).
- [x] Leak scan and masker tickets, from the review of docs/sdlc/changes/2026-11-22-m-leak-scan-limits.md (C4-6, C4-8/S-7, trailing dots and S-5 are done there; the rest but these in docs/sdlc/changes/2026-12-19-l-q2-leak-scan-tickets.md): 2026-11-22-m-leak-scan-limits (2026-11-22); done in 2026-12-19-m-q16-leak-scan-residuals (2026-12-19), L-4 with no change (nothing wrong found)
  - the non-session cookie rule's residual cases (L-3, SR2-5); a comma after is/was (L-4);
  - a 9-group IPv6 followed by another port (SR3-5); some ordinary links masked, not routed (SR4-4);
  - their review reports are gone: each needs the text that goes wrong before it can be fixed.
- [x] Leak scan and masker tickets from the review of docs/sdlc/changes/2026-12-19-l-q18-leak-masker-leftovers.md (its Review, Tickets): 2026-12-19-l-q18-leak-masker-leftovers (2026-12-19); all but the owner's calls done in 2026-12-20-l-q21-leak-masker-tickets (2026-12-20), the owner's calls in 2026-12-20-s-set-line-login-value and 2026-12-20-s-short-zero-context (2026-12-20)
  - owner's calls: a value in the Set line's description slot (`` `MEMBER_AUTH` (sunflower) ``) passes, and since 2026-12-20-l-q21-leak-masker-tickets the same without backticks (SR2-2, C2-2, SEC-4), done in 2026-12-20-s-set-line-login-value (owner's choice 2a); the short zero form masks `items[0:5000]` and refuses drafts quoting it (SR1-4, C1-6), done in 2026-12-20-s-short-zero-context (owner's choice 3a);
  - done in 2026-12-20-l-q21-leak-masker-tickets: C2-3 to C2-8, SR1-5, SR1-6, C1-9, C1-11, C3-1 (SR2-3, SR2-4, SR2-5 with them).
- [x] Leak scan tickets from the review of docs/sdlc/changes/2026-12-19-l-q2-leak-scan-tickets.md: 2026-12-19-l-q2-leak-scan-tickets (2026-12-19); all done in 2026-12-19-l-q18-leak-masker-leftovers (2026-12-19)
  - `_holds_login` excludes the checked account's own `<NAME>_AUTH` in any case and without `$`, so `member_auth=sunflower` is missed for account `member` (SR2-2, C2-1); the `Set before running:` line's `<NAME>_AUTH` still refuses an account whose login is its own upper-cased name (SR2-3, owner's call);
  - `browser.FRAME` is cubic within its 300-character cap and misreads `at 12/19/2026 10:30:45` and eval frames (SR2-4, C2-3);
  - logins missed: a boolean attribute (`required`) between name and value, an HTML tag after "is:", `is:\n1. member` (SR2-5); a JSON-escaped empty pair is crossed (C2-2);
  - the masker misses short loopback forms after double-encoded or `\U` escapes (SR2-6; needs decoding in the masker); octal loopback `0177.0.0.1` (SR1-9); `\v`, `\f` in the userinfo look (SR1-8);
  - `secrets_scan._text` reads through a linked folder (SR1-7, unconfirmed); a HEAD reply's raw `Content-Length` (SR1-10); `127.0.0.2` targets get no loopback alias in `LOCAL_HOSTS` (C7, unconfirmed); a drive-relative Windows spec path (C9, unconfirmed).
- [x] Left from the Part 3/5 tickets and their review, in docs/sdlc/changes/2026-11-22-m-replay-departure-tickets.md's Review: 2026-11-22-m-replay-departure-tickets (2026-11-22); S2-6, CR-12, R2-13, L3-1, S2-4, L3-2 and S2-5 done in 2026-12-19-l-q3-replay-departure-leftovers (2026-12-19)
  - the hunter writes its draft through a quoted heredoc (S2-6); needs a `drafts.py` check or a Write tool for the hunter;
  - dedupe the target-independent draft checks in `drafts.leaks` (CR-12);
  - render runs twice in reference mode (part 3 R2-13);
  - `_leaves_base`: a `%` produced by NFKC, division and fraction slashes, and other non-standard decoder spellings (L3-1, S2-4); rare legitimate paths now refused (`/a/.../b`, `/x/.;v=1`, `%25u` data), with no reason in the refusal (L3-2, S2-5, L1);
  - (L3-3 done in 2026-11-23-s-drafts-origin-error; R2-6 done in 2026-11-23-s-oracle-deep-json) from that review: (S1 done in 2026-11-23-s-drafts-origin-userinfo; L1, a `\` or drive letter in a drafts folder part escaping `~/.bug-hunter` on Windows, done in 2026-12-14-s-windows-drafts-escape); (S2, git stderr in `throwaway.py` and `oracle.py` errors quoting a remote, done in 2026-12-14-s-git-stderr-remote);
- [x] Review tickets from 2026-12-19-l-q3-replay-departure-leftovers (2026-12-19), done in 2026-12-20-m-q20-draft-heredoc-delimiter:
  - the `BH_DRAFT_END` check runs after the hunter's heredoc already ran, so it drops a cut draft but can't undo its commands; a random delimiter per run, or a `replay` that reads the draft from stdin (security M-2, code M5);
  - long non-ASCII paths behind a `%25` layer may take extra decode rounds through `_leaves_base`'s Latin-1 child; probe 30 mixed CJK, Greek and accented characters, encoded once and twice (code N3, unconfirmed).
- [ ] Review tickets from 2026-12-20-m-q20-draft-heredoc-delimiter (2026-12-20):
  - a browser hunter still writes `bh-repro.spec.ts` through the fixed `<<'BH_TEST_END'` heredoc in its own shell, and a test quoting page text could end it early (`agents/bug-hunter.md:62`; security S2, code C2);
  - `commands/hunt.md` step 2 doesn't say how `/hunt` saves a hunter's draft to `$RUN/drafts/`; a shell heredoc with a fixed delimiter in the owner's shell could be cut by the draft's text: say to write it with the Write tool (code C3).
- [x] Git error tickets from the security review of 2026-12-14-s-git-stderr-remote (2026-12-14):
  - an earlier `error: RPC failed; curl N Could not resolve host: X` line is chosen before the `fatal:` line, and an unconfigured host there isn't masked (SEC-3, unconfirmed with real git: needs a server that drops a POST);
  - server text in `fatal: remote error: …` is printed unmasked, escaped (SEC-4);
  - a double-quoted URL or one with spaces escapes the shape mask; git doesn't print them so today (SEC-5). Done in 2026-12-20-s-q19-git-stderr-leftovers (2026-12-20)
- [ ] Git error tickets from the security review of 2026-12-20-s-q19-git-stderr-leftovers (2026-12-20):
  - server text with no `remote:` marker is still printed: over ssh the server's own stderr can start `fatal:` before git's `fatal: Could not read from remote repository.`, and git quotes server lines bare in `invalid ls-refs response: …`, `invalid shallow line: …`, `bad line length character: …` (SEC-1, medium; owner's call: prefer git's last `fatal:` line, cut after those phrases);
  - `_git_error`'s host-reason phrases miss `SSL_ERROR_SYSCALL in connection to <host>:443` and ssh's `Connection reset/closed by <host> port 22`, which leak only with no `fatal:` line (SEC-2, unconfirmed: look for such real git output; or cut an `error: RPC failed` line after `curl <n>`);
  - an unquoted URL holding `: ` leaks what follows it (`https://h/a?t=AB: SECRET/…`), the limit of running a URL to git's `: ` (SEC-3);
  - each stderr line isn't capped before masking, so a server's 32k-character line costs 3.4 s of regex time (SEC-4, low);
  - an apostrophe in a contraction starts the quote mask (`fatal: couldn't find remote ref main` → `fatal: couldn<remote>`) (SEC-6, low, since 2026-12-14).
- [x] `post.py` hangs instead of refusing a locked drafts folder on Windows with Python 3.12: `tempfile.mkstemp` retries a refused create up to `os.TMP_MAX` (2^31) times there, because `os.access` can't see a deny ACL (3.13+ stops after 20). The two `tests/test_post.py` lock tests skip on 3.12 and stay in `.sdlc/baseline.md` until this is fixed. Found by the first `windows-latest` run in 2026-11-22-m-windows-suite (2026-11-22). Done in 2026-12-01-s-post-lock-py312 (2026-12-01)
- [ ] Drafts folder tickets from the security review of 2026-12-14-s-windows-drafts-escape (2026-12-14):
  - on Windows, origin parts that differ only by a trailing dot or space (`acme./web`, `acme /web`) or by letter case share one folder, so one repo can read another's drafts and `targets.json`; refusing them would reject origins accepted today, so it's the owner's call (S3);
  - a Windows local-path origin with backslashes (`C:\src\repo.git`) is now refused, while `C:/src/repo` falls back to the local name; treat drive-letter paths as "no origin" (S4);
  - a device name (`CON`, `NUL`, `COM1`) as an origin part: folder creation likely fails on older Windows, nothing escapes; confirm on a Windows machine (S5, unconfirmed).
- [ ] `findings.py` and `secrets_scan.py` also create temp files with `tempfile.mkstemp`, so on Windows with Python 3.12 they spin on a folder locked by a deny ACL the same way `post.py` did; move `post._create_temp` somewhere shared and use it there. Out of scope of 2026-12-01-s-post-lock-py312 (2026-12-01)
- [ ] The fake `gh` in `tests/conftest.py` (`build_fake_gh`) doesn't work with Homebrew's framework Python on macOS: a symlinked framework binary ignores the fake venv's `pyvenv.cfg`, so `fake_gh.pth` never loads and four `tests/test_post.py` tests fail with "gh is not logged in". uv's standalone Pythons work. Found in 2026-12-01-s-post-lock-py312 (2026-12-01)
- [ ] `throwaway.py`'s `_clear_read_only` repeats `scratch.py`'s Windows read-only helper (`_clear_read_only` / `_remove_tree_windows`); share one. Review r2 L-a of 2026-11-22-m-windows-suite (2026-11-22)
- [ ] The Windows half of `throwaway.py`'s `_rmtree` is tested mostly by monkeypatching `WINDOWS` on POSIX, and nothing tests a WinError 32 sharing violation (an antivirus scanner holding a fresh pack open). Add a Windows-run test, and a bounded retry if CI ever shows WinError 32. Review r2 L-b of 2026-11-22-m-windows-suite (2026-11-22)
- [ ] `isolate.py` review tickets from 2026-11-22-m-isolate-followups (2026-11-22):
  - secrets are found by name shapes, so each review finds the next shape; the structural fix is an allowlist of variables that pass through (S6 of 2026-11-23-s-isolate-key-names, where key, PIN, PAT, cookie and session names are done; separator-less names such as `STRIPEKEY` stay missed, S9);
  - odd names for key or cert files: the owner decides whether they stop isolation (R2-3);
  - an odd PROXY name holding a harmless `@` stops isolation; it fails closed (R3-4);
  - `BASH_FUNC_token+x%%` is refused rather than removed; the safe side;
  - bash 5 keeps a failed `%%` function import as a variable; only a home path can survive that way (L2);
  - Windows session: Git for Windows' ssh with `-F /dev/null`, real `=C:` and JetBrains variables, and the AC-001 fake-ssh and function-body tests under Git Bash.
- [ ] Improve how well `/hunt` finds bugs, in this order (planned to start the week of 2026-11-23); from the 19 B0 runs in `knowledge/runs/`, which measured only that kept drafts reproduce, not missed bugs or maintainer acceptance (2026-11-20)
  1. **Scoring benchmark:** 2–3 pinned repos per stack, about 10 planted bugs each with no hints in comments; score how many it finds, how many kept drafts are wrong, how often the verifier passes a bad draft, and cost per real bug. Run before and after each change. Built in 2026-12-01-l-hunt-benchmark (`bench/`, 8 cases); its first paid baseline run is the next item.
  1a. **Baseline run:** `python3 bench/bench.py run --runs 2` at current `main` (about $80; `--quick` about $24), the result committed in `bench/results/` and a `knowledge/runs/` record; then label the "to triage" drafts in `bench/labels/`. Owner OKs the cost first. Left out of 2026-12-01-l-hunt-benchmark by the owner's choice (2026-12-01).
  2. **Stricter verifier:** a checklist (every claim shown in its output, every cited line holds the quoted code), a script that checks line contents rather than just that the line exists, and bad drafts planted in the benchmark (defects 5, 8 and 10).
  3. **More bugs per run:** two hunters with different focus per part (input edge cases vs state and error paths), checking whether recent fixes and closed issues are complete, and `--since <ref>` to hunt only changed files.
  4. **Don't lose proven bugs:** in live mode, keep an offline-only proof as an offline draft (runs 12, 14 and 17); the browser prompt names only the accounts a test uses (Part 4 run).
  5. **Honest cost preview:** base it on the recorded runs (370k–1.8M processed tokens per hunter, not 100k) and show a range.
  6. **Outside check:** file 5–10 existing drafts upstream (godotenv exit code, json-server `_dependent` delete) and record whether each is accepted, fixed or closed as intended.
- [ ] Make `/audit` say whether code is safe to deploy, in three projects in this order (planned for the week of 2026-11-23). From the 2026-11-20 brainstorm; CI is skipped for now (2026-11-20)
  1. **Verdict and report:** build 2026-11-20-m-audit-verdict. Define is done and its design is approved; it stopped before Build. Resume with `/sdlc:start`, check the 12 ACs in `docs/sdlc/changes/2026-11-20-m-audit-verdict.md`, then build. Done in 2026-11-20-m-audit-verdict (2026-11-22).
  2. **Stack coverage:** brainstorm it, then build it. It covers checklists for React, TypeScript, Go, Rust, Python and PHP; OSV-Scanner for every lockfile; and Semgrep hits as leads the auditors must confirm, asking the owner to install a missing tool when it's needed. It also adds checklist items for OWASP 2025 A04 and A06–A10. Done in 2026-11-23-l-audit-stack-coverage (2026-11-23).
  3. **Live `/audit --target`:** brainstorm it, then build it. It proves code findings and probes headers, CORS, rate limits and logout on dev or UAT through `live_proxy.py`, with two or more test users of different roles and writes allowed. Never production.
- [ ] `/audit` verdict follow-ups, round 2: tickets from the reviews of 2026-11-22-m-audit-verdict-followups (2026-11-22; L-A and L-1 done in 2026-11-26-s-report-unpaired-finding; R3-L4 and M-2 in 2026-11-26-s-history-unknown-by-script; L4 in 2026-11-23-s-report-unsealed-note and 2026-11-26-s-dedupe-unsealed-note):
  - this run's own files in `$RUN` (scope, converted findings, verdicts) aren't sealed (SEC-3);
  - single-branch clones (R3-L3's submodule half done in 2026-11-23-s-scope-submodules-in-paths);
  - `GIT_NO_LAZY_FETCH`'s floor is kept at 2.45.1 as a margin until 2.44.0 is confirmed (L-B);
  - test gaps: the filter and transport tests are skipped on Windows (L7); simplifications (L5); L-4, L-5, L-6 (`drafts.drafts_dir` reads the environment).
- [ ] `bench/bench.py` review tickets from 2026-12-01-l-hunt-benchmark (2026-12-01):
  - the comment check misses a line added inside a comment or docstring opened more than 3 lines above its hunk; checking each added line against the whole planted file in `prepare` (with `tokenize` for Python) would close it (r3 C-1);
  - a `/hunt` whose hunters ran but whose session stopped on another question than the save one scores `ok` with 0 found (r3 L-2); two runs finishing in the same second race on the result folder name, and the error doesn't say where the run is (r3 L-1);
  - `report` doesn't show `cannot_run`, only `result.json` does (r2 L-b); `_write_text` doesn't fsync the folder after the rename (r2 L-d); two rare root-cause spellings are still unread (r2 M5);
  - `bug_hunter_commit` doesn't say when the tree was dirty, so two uncommitted before/after runs record the same sha (r1 L3); a background process holding claude's stdout makes a finished case wait for `--timeout` (r1 L7); no test for git never prompting (r1 M9);
  - some bad drafts' output is real (godotenv 03, markdown2 04, json-server 05): a `REPRODUCES` there measures a verifier that doesn't check cited lines or Expected, which `/hunt` step 2 is meant to fix; revisit once step 2 lands (r1 L5).
- [x] `tests/test_live_proxy.py::test_budget_and_rate` is flaky under load: it joins its 6 threads with a timeout and doesn't check they finished before the 7th request that expects 429. Failed twice in full runs during 2026-12-01-l-hunt-benchmark, passes alone (2026-12-01). Done in fix-flaky-budget-rate-test (2026-12-12): checks the threads finished, keeps a failed call's error, and times the batch from the test instead of the stub's arrival gaps
- [ ] `drafts.py check` test-heredoc tickets from the security review of 2026-12-20-s-q26-test-heredoc-delimiter (2026-12-20):
  - S1 (medium): the one-`BH_TEST_END` rule only fires on the exact opener `<<'BH_TEST_END'`; `<< 'BH_TEST_END'`, `<<"…"`, `<<-'…'`, `<<\…`, an unquoted `<<BH_TEST_END` or a `<TEST_END>` placeholder skip it, so a browser draft's test can still cut its heredoc in the verifier's shell or a "Fix here" re-run. Fail closed: in a browser draft, refuse any test-heredoc opener but exactly `<<'BH_TEST_END'`, leaving input-file heredocs alone.
  - S2 (medium, unconfirmed): a fence line then a `## ` line inside the quoted test may end the Steps section early, so only an injected `BH_TEST_END` is counted; probe `drafts.problems()` on such a draft and count end lines over the whole draft.

## Upstream

Need a change in the upstream `contracts` package first, then a small change here (moved from the open items 2026-12-01; see [plan.md](plan.md)):

- [ ] a public structured runner, so `replay` stops calling contracts' private `_run_steps`/`_Fail` and reading their wording (S2-7 of 2026-11-22-m-replay-departure-tickets)
- [ ] contracts' departure ID pattern (`^D-[0-9]{3,}$`) has no upper bound and allows a trailing newline (2026-11-22-m-replay-departure-tickets)
- [ ] contracts' `check_lock` and `check_criteria` read stories differently (R2-6 of 2026-11-22-m-oracle-tickets)

## Done

- [x] Leak check for word-like logins, review tickets left after round 2 of 2026-11-09-s-login-word (2026-11-09). Done in 2026-11-22-m-leak-check-followups (2026-11-22)
  - A word after a second word between field and value is missed: `<input name="password" value="member">`, `{"name":"token","value":"member"}`, `the password is member` (round 2, M-2).
  - A lowercase-only random token of 6–15 letters (`qwxzkvbnmt`) is treated as a word and counts only in credential context (round 2, L-2).
- [x] `oracle.py` (part 2) review tickets: the Citations and Scope groups, and the Efficiency and Reuse tickets that needed no file another lane owned. Done in 2026-11-22-m-oracle-tickets; what was left is the next item (2026-11-22)
- [x] Part 3 review tickets (S2-5, S2-7's opener and wording half, R2-10, R2-12) and Part 5 review tickets (CR-4, CR-6, CR-9, R2-10, R2-11, R2-12): done in docs/sdlc/changes/2026-11-22-m-replay-departure-tickets.md
- [x] Make the test suite pass on Windows: the 19 Windows-only failures in `.sdlc/baseline.md` (fake `gh` that Windows can run without passing titles through `cmd.exe`, `USERPROFILE` in the drafts and findings fixtures, POSIX-mode asserts, read-only git objects, CRLF and forbidden names in fixtures, symlink privilege), then add a `windows-latest` CI runner — left out of the Windows isolation change on purpose; 2026-11-06-m-windows-isolation (2026-11-06). Done in 2026-11-22-m-windows-suite (2026-11-22); two 3.12-only skips remain
- [x] Small `isolate.py` follow-ups from the Windows isolation review:
  - match 8.3 short names (needs `GetLongPathNameW`);
  - match a quoted value with a space inside the quotes;
  - give a one-line error instead of a traceback for an unpaired UTF-16 surrogate in a Windows env value, and fix that test's skip reason;
  - drop the extra `lstat` calls in the path fallback;
  - narrow the test guard's PATH filter so it stops hiding Homebrew's other tools on macOS.

  Review tickets (CR5, CR10, R3-1, R3-2, S4). Not bugs on the command path; 2026-11-06-m-windows-isolation (2026-11-06). Done in 2026-11-22-m-git-env-allowlist (2026-11-22)
- [x] `isolate.py` passes every other inherited `GIT_*` override through: `GIT_SSH`, `GIT_SSH_COMMAND`, `GIT_ASKPASS`, `SSH_ASKPASS`, `GIT_PROXY_COMMAND`, `GIT_EXEC_PATH`, `GIT_TEMPLATE_DIR`, `GIT_EXTERNAL_DIFF`, `GIT_PAGER`/`GIT_EDITOR`, `GIT_CONFIG`/`GIT_CONFIG_SYSTEM`, and `GIT_DIR`/`GIT_WORK_TREE`/`GIT_INDEX_FILE` (caught only when they point into the home; a `GIT_DIR` at the target would let a hunter edit it). Structural fix: unset every inherited `GIT_*` except an allowlist (`GIT_CONFIG_GLOBAL`, `GIT_CONFIG_NOSYSTEM`, `GIT_TERMINAL_PROMPT`, `GIT_SSL_CAINFO`). Security review S1 of 2026-11-22-s-git-config-env (2026-11-22). Done in 2026-11-22-m-git-env-allowlist (2026-11-22)
- [x] `isolate.py` follow-ups from the review of 2026-11-22-m-git-env-allowlist (2026-11-22):
  - `GIT_SSL_CAPATH` and `GIT_PROXY_SSL_CAINFO` are now dropped, so git TLS breaks behind a corporate proxy that sets only those; keeping `GIT_SSL_CAPATH` was declined at Define, so revisit only if an owner hits it (R2-2, CR4);
  - plain `ssh` finds the owner's `~/.ssh` through the password database, not `HOME`, so git over SSH can still use the owner's keys; an isolation `GIT_SSH_COMMAND` with `-F /dev/null` and no identity would close it (CR5);
  - `_refuse_links` on the descriptor path checks entries by path (`os.path.islink(folder / name)`), not through the opened descriptor (R2-7);
  - variable names that aren't shell identifiers (`npm_config_//registry.npmjs.org/:_authToken`) can't be unset, so they survive; proxy URLs with credentials pass through (security, outside the diff).

  Done in 2026-11-22-m-isolate-followups (2026-11-22); `GIT_SSL_CAPATH` and `GIT_PROXY_SSL_CAINFO` stay declined. Its review tickets are the next item.
- [x] `throwaway.py`: when cleaning up a refused copy fails, `_main` prints only "couldn't copy: <error>", so the refusal reason is lost and the partial copy left at dest isn't named. Catch the cleanup failure next to the refusal and say both. Review r1 L1 of 2026-11-22-m-windows-suite (2026-11-22) Done in 2026-11-23-s-throwaway-cleanup-message (2026-11-23)
- [x] `/audit` verdict follow-ups, from the reviews of 2026-11-20-m-audit-verdict (R3-3, R3-5, R3-6, SR3-4, N4, N8, SR2-9, M6, N9, N11, N12, SR2-5, SR3-2, S6, SR3-6, S8, F3) (2026-11-22). Done in 2026-11-22-m-audit-verdict-followups; its review tickets are the open item above (2026-11-22)

- [x] Won't fix, known limits or kept by decision (closed in the plan for the week of 2026-11-23, with the owner's OK) (2026-11-20)
  - Leak scan: a protocol-relative `//plainname` with no scheme isn't counted (known limit, README); a loopback alias on the target's port refuses a finding the masker would pass (C4-1, kept by decision); substring matching over-refuses longer names (the safe side); expanded IPv6 and punycode spellings; a 1 MB draft costs about 3 s and 97 MB to scan (bounded, R6-3).
  - Login word: rare prose still refused (`Auth: member`, `a bearer member`), the safe side.
  - oracle.py: `tests/test_oracle.py` hostile-input matrices beyond the minimal-testing rule.
- [x] `tests/test_departures.py:103` E501: already fixed, `uv run ruff check .` passes on `main` (2026-11-20)
- [x] `scratch.py clean` on Windows can't remove a read-only folder: `tests/test_scratch.py::test_clean_reports_size_and_removes_read_only_trees` fails with "Access is denied" on `hunter-1/home/go/pkg/mod/example.com@v1` (Go makes its module cache read-only), on `main` (v0.5.0) too, so a hunt's run folder on Windows is left partly behind. Its own S fix; baselined in 2026-11-09-m-scratch-tickets (2026-11-11). Done in 2026-11-12-m-windows-seal-and-clean; passes on Windows (2026-11-12)
- [x] Decide whether `isolate.py` should also unset inherited `GIT_CONFIG_PARAMETERS`, `GIT_CONFIG_COUNT` and `GIT_CONFIG_KEY_*`/`GIT_CONFIG_VALUE_*`, which can inject git config (a credential helper) without any file — found in the Windows isolation change, not asked for there (2026-11-06). Done in 2026-11-22-s-git-config-env (2026-11-22)
- [x] Live-target tokens in `targets.json` expire mid-workflow: the CRM rebuild's bearer tokens last ~15 minutes, so someone ran a scratch script before every `/hunt` to mint fresh ones. Options: a token-refresh hook (a command `targets.json` names, run before the hunt and on a 401), or account credentials in `targets.json` so the hunter signs in itself (weigh against the secrets rules in `.claude/rules/sdlc-sensitive.md`). Raised by product-rebuild, CRM S1–S4 issue list item 5e (crm-workbench `plan/drafts/product-rebuild-issues-S1-S4.md`, commit 1f60997); evidence from crm-rebuild-sdlc-23 (2026-11-17). Done in 2026-11-17-m-token-refresh with the refresh command (2026-11-17)
