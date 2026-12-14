# A git error never quotes a remote's URL

## Why

Plan change **C5**, second half (docs/sdlc/plan.md, week of 2026-11-30); the first half is `2026-12-14-s-windows-drafts-escape` (L1). Request (owner, 2026-12-14): "làm C5 (Windows drafts-folder escape L1 + git stderr S2 trong `throwaway.py`/`oracle.py`) qua `/sdlc:start`, ghi rõ change name C5". Todo item: "git stderr in `throwaway.py` and `oracle.py` errors could quote a remote from a blobless clone (S2, unconfirmed)" (S2 of docs/sdlc/changes/2026-11-23-s-drafts-origin-error.md).

Proof, `oracle.py`: a blobless clone whose promisor remote is `https://127.0.0.1:9/acme/web.git?private_token=QSECRET` needs blobs only that remote holds, and `oracle.py scope` prints `error: git log failed: fatal: unable to access 'https://127.0.0.1:9/acme/web.git?private_token=QSECRET/': Failed to connect…`. Git hides the URL's user info but keeps the query token and the host (`tests/test_oracle_review.py › test_a_git_error_never_quotes_the_promisor_remote`, failing now).

Proof, `throwaway.py`: `_make` returns `git clone failed: <all of git's stderr>`, printed as `error: …`. With git 2.54 the clone of a blobless repo fails without quoting the remote (upload-pack has refused lazy fetches since 2.45), but older git lazy-fetches there and its stderr carries the promisor URL; the stderr is also printed whole, so a `remote:` line, a CR or an escape sequence reaches the terminal (`tests/test_throwaway.py › test_a_failed_clone_never_quotes_a_remote`, failing now; git's stderr is stubbed at the subprocess boundary, since git 2.54 can't produce it).

Root cause: both scripts print git's own message, which can quote a remote URL (with a token outside the user info) and comes partly from the remote side, without masking or escaping it.

## Decisions

- One helper, `drafts._git_error(stderr, remotes)`, used by both scripts: it takes git's first `fatal:` or `error:` line (else the first line); masks everything from the first single quote on (a quote inside a URL or token breaks pairing), keeping the text after the last quote only when it follows a closing quote and holds no `: ` (curl's or ssh's reason names the host again: `unable to access <remote>`); masks every word holding `://` or `@`; masks the host of every configured remote (`remotes` is `git config --get-regexp REMOTE_CONFIG`: `remote.*.url`, `pushurl` and `url.*.insteadOf`), wherever it appears, since git prints a `git://` host bare (`unable to look up <host> (port 9418)`) and rewrites URLs but not their hosts; escapes control and format characters; and caps the line at 300 characters. `drafts.py` already holds the shared origin and URL helpers that `oracle.py` imports; `throwaway.py` now imports it too (standard library only). Private (`_git_error`), as `live_proxy.py` imports `_host`.
- URLs masked by shape, hosts by the configured remotes: git rewrites the URL it prints (user info dropped, a `/` added, `insteadOf` applied), so the configured URL can't be matched, but the host survives. Git quotes URLs and paths alike, so a quoted path is masked too; the caller already names the repo. Ruled out: printing no git text at all (loses "not a git repository" and other reasons the owner needs); matching the configured URLs.
- The `does not have any commits yet` check in `oracle._git` keeps reading the raw stderr.
- Platforms: unchanged (macOS, Linux, Windows); no new process.

## Acceptance criteria

- AC-001: when a git call in `oracle.py` fails because the promisor remote can't be reached (an https URL with a query token, a `'` in its path or token, a `git://` host), the one `error: git log failed: …` line holds no part of the remote's URL (host, path, query token).
- AC-002: when `throwaway.py`'s clone fails with a stderr that quotes a remote URL and holds several lines, CRs and an escape sequence, or names a configured `git://` host bare, the reason is one line starting `git clone failed` with no part of the URL and no control character.

## Acceptance tests

| AC | Test | Run |
|---|---|---|
| AC-001 | tests/test_oracle_review.py › test_a_git_error_never_quotes_the_promisor_remote | `uv run pytest tests/test_oracle_review.py -k test_a_git_error_never_quotes_the_promisor_remote` |
| AC-002 | tests/test_throwaway.py › test_a_failed_clone_never_quotes_a_remote | `uv run pytest tests/test_throwaway.py -k test_a_failed_clone_never_quotes_a_remote` |

## Must never break

- A corrupt history still gives one `error: git log failed:` line and no traceback: `tests/test_oracle_review.py` (the loose-object test).
- An unborn repo with staged files is still an empty history in `oracle.py`.
- `throwaway.py` still copies a repo and refuses the cases it refuses today: `tests/test_throwaway.py`.

## Out of scope

- Other scripts that print a tool's stderr (`findings.py`'s npm and scanners, `known.py`'s `gh`): not git remotes; a ticket if a review finds one quoting a URL.
- S3 (Windows folder collisions) and the other drafts-folder tickets: the owner decides later.

## Review

- **Fired and ran:** security, because risk is high; on opus. Code review didn't fire (no public surface: the helper is private, `_git_error`); the owner chose security only (2026-12-14).
- **Verdicts:** `.sdlc/.work/findings/2026-12-14-s-git-stderr-remote/security-r1.md` → FAIL — SEC-1, SEC-2; `security-r2.md` → PASS.
- **Fixed:** SEC-1 (a `'` in the URL or token broke quote pairing and printed the token: everything from the first quote is masked now); SEC-2 (`git://` hosts printed bare: the configured remotes' hosts are masked anywhere). Both test first, with real git (AC-001 runs six promisor URLs) and in AC-002; deviations logged, red re-proven at e7476de. From round 2, inside the lines this change touched: SEC-R2-1 (a percent-encoded host is masked decoded too, tested), SEC-R2-2 (empty and one-letter hosts aren't masked, so the line stays readable), SEC-R2-3 (an OSError from the `git config` lookup falls back to shape masking instead of a traceback).
- **Tickets** (in `docs/sdlc/todo.md`): SEC-3 (an earlier `RPC failed … resolve host` line naming an unconfigured host; unconfirmed), SEC-4 (`remote error:` server text printed, escaped), SEC-5 (double-quoted or spaced URLs; git doesn't print them so). Note from round 2: `GIT_REMOTE_WORD` is slow on a single 16k-character word (0.8 s), not a leak.
