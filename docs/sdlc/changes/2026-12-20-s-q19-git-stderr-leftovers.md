# A git error never names a host or prints the server's text

## Why

**Request (verbatim):** Q-019: "Fix the git error tickets from the security review of 2026-12-14-s-git-stderr-remote: mask an unconfigured host in an earlier `RPC failed … resolve host` line (SEC-3), stop printing unmasked server text from `fatal: remote error:` (SEC-4), and mask double-quoted or spaced URLs (SEC-5)." (queue row Q-019, source todo:f15e14abe6, approved by the owner.)

`oracle.py` and `throwaway.py` print one line of git's stderr through `drafts._git_error`. Three cases left by that change's security review still reach the terminal (and from there a draft or a log):

**Bug:** `tests/test_q19_git_error_leftovers.py` fails today.
- SEC-3: `_git_error` takes the first `fatal:` *or* `error:` line, so `error: RPC failed; curl 6 Could not resolve host: secret-host.example` is printed before the `fatal:` line after it; only *configured* hosts are masked, and curl's, ssh's and git's own reasons name the host bare (`resolve host:`, `connect to X port`, `look up X`).
- SEC-4: `fatal: remote error: <text>` and `remote: <text>` lines carry what the server sent, printed whole (escaped).
- SEC-5: only `'` starts the quote mask, and the URL mask stops at a space, so `"https://h/a b?t=TOKEN"` or an unquoted URL with a space leaves the part after the space.

Root cause: the helper trusts git's line choice and word boundaries to bound a remote's text, when the host can sit in a reason phrase, the server writes free text, and a URL can hold spaces or be double-quoted.

**The user's words:** None asked.

## Decisions

| Decision | Ruled out | Why |
|---|---|---|
| Prefer the first `fatal:` line, then the first `error:` line, then the first line that isn't `remote:` | First `fatal:` or `error:` in order | git's `fatal:` line says why it gave up; earlier `error:` lines are curl's and ssh's details naming the host |
| Mask the word after `resolve host`, `resolve proxy`, `resolve hostname`, `connect to (host)` and `look up` | Masking every dotted word | A dotted-word mask hides `.git`, file names and versions the owner needs |
| Cut everything after `remote error:`, and after a leading `remote:` | Escaping it (today) | Server text is untrusted and can name tokens and hosts no config lists |
| Treat `"` like `'` for the quote mask, and let a `://` URL run to the next `: ` or the line's end | Word-only URL mask | A URL with spaces has no word boundary; git's reason follows `: ` |

**Proposals not asked for:** None.

## Acceptance criteria

- **AC-001** Given git's stderr names a host no remote configures, in an earlier `error: RPC failed` or `ssh:` line, or in curl's, ssh's or git's reason (`resolve host`, `connect to … port`, `look up`), when `_git_error` builds the line, then the host is masked and a later `fatal:` line is the one printed.
- **AC-002** Given a `fatal: remote error: …` or `remote: …` line, when `_git_error` builds the line, then none of the server's text is printed, and the line still says `fatal: remote error:`.
- **AC-003** Given a double-quoted URL or a URL holding a space, when `_git_error` builds the line, then no part of its host, path or query is printed.

## Acceptance tests

| AC | Test | Run |
|---|---|---|
| AC-001 | tests/test_q19_git_error_leftovers.py › test_an_unconfigured_host_in_a_git_error_is_masked | `uv run pytest tests/test_q19_git_error_leftovers.py -k "test_an_unconfigured_host_in_a_git_error_is_masked or test_the_fatal_line_is_printed_before_an_earlier_error_line"` |
| AC-002 | tests/test_q19_git_error_leftovers.py › test_the_server_text_in_a_git_error_is_never_printed | `uv run pytest tests/test_q19_git_error_leftovers.py -k "test_the_server_text_in_a_git_error_is_never_printed or test_a_remote_error_still_says_the_server_refused"` |
| AC-003 | tests/test_q19_git_error_leftovers.py › test_a_double_quoted_or_spaced_url_in_a_git_error_is_masked | `uv run pytest tests/test_q19_git_error_leftovers.py -k test_a_double_quoted_or_spaced_url_in_a_git_error_is_masked` |

## Must never break

- A plain git error stays readable (`fatal: not a git repository …`, `the remote end hung up unexpectedly`): `test_a_plain_git_error_stays_readable`.
- The earlier cases still hold: `tests/test_oracle_review.py › test_a_git_error_never_quotes_the_promisor_remote`, `tests/test_throwaway.py › test_a_failed_clone_never_quotes_a_remote`.
- A failure is one line, never a traceback.

## Out of scope

- `GIT_REMOTE_WORD`'s cost on one very long word (a review note, not a leak).
- Other tools' stderr (`findings.py`, `known.py`).

## Review

- **Recommended and chosen:** security, because risk is high; chosen by the trigger list (S), on opus. Code review didn't fire (`## Public Surface` is none).
- **Verdicts:** security → `.sdlc/.work/findings/2026-12-20-s-q19-git-stderr-leftovers/security-r1.md` → PASS.
- **Fixed:** SEC-5 (low, in this change's lines): the host-reason mask hit ordinary words after `look up` (`unable to look up current user` → `<remote> user`); `look up` now masks only before git's `(port …)`, proven by `test_a_plain_git_error_stays_readable`.
- **Tickets** (in `docs/sdlc/todo.md`): SEC-1 server text with no `remote:` marker (ssh's raw stderr, `invalid ls-refs response: …`; owner's call), SEC-2 more host-naming reasons (unconfirmed), SEC-3 an unquoted URL holding `: `, SEC-4 no per-line cap before masking (regex cost), SEC-6 a contraction's apostrophe starts the quote mask (since 2026-12-14).
- **Drift and manual checks:** two test-change deviations: AC-003 adds an unclosed quote (found while building), and the readable-error test adds `look up current user` (SEC-5); red re-proven at 428c287 both times.
- **Security:** no high; mediums SEC-1–SEC-3 are tickets, not bugs in the request's scope; no traceback path found.
