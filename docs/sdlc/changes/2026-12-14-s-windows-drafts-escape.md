# No origin URL can put the drafts folder outside ~/.bug-hunter on Windows

## Why

Plan change **C5**, first half (docs/sdlc/plan.md, week of 2026-11-30). Request (owner, 2026-12-14): "làm C5 (Windows drafts-folder escape L1 + git stderr S2 trong `throwaway.py`/`oracle.py`) qua `/sdlc:start`, ghi rõ change name C5". Todo item: "Windows: a `\` or drive letter in a drafts folder part can escape `~/.bug-hunter`, L1 there" (L1 of docs/sdlc/changes/2026-11-23-s-drafts-origin-userinfo.md). C5 holds two intents, so it ships as two S changes: this one (L1, `drafts.py`) and then `2026-12-14-s-git-stderr-remote` (S2, `throwaway.py` and `oracle.py`).

Proof: `_origin_parts` splits the origin's path on `/` only, and `drafts_dir` joins the parts under `Path.home() / ".bug-hunter"`. With Windows path rules (`PureWindowsPath("C:/Users/a").joinpath(".bug-hunter", *parts, "drafts")`):
- `git@host:D:/x` gives the parts `host`, `D:`, `x` and the folder `D:x\drafts`, on another drive;
- `https://host/\\srv\share/x` gives `\\srv\share\x\drafts`, a UNC path, so Windows also authenticates to `srv` when the folder is made;
- `https://host/a/..\..\x` climbs two levels out of `.bug-hunter`;
- `https://host/a/.. /x`: Windows trims the trailing space and reads `..`;
- `https://host/a:b/x` gives `a:b\x\drafts`, a drive-relative path.

Root cause: the check for a bad part (`""`, `"."`, `".."`) knows POSIX separators only. A `\`, a `:` (drive letter, alternate data stream) or a part Windows trims to a dot part passes it.

## Decisions

- An origin part that holds `\` or `:`, or that is only dots and spaces (Windows trims trailing dots and spaces, so `.. ` and `...` read as `..` or empty), is refused with the usual `NO_FOLDER` error, which never prints the URL. Refused on every platform, so one origin names the same folder (or is refused) on macOS, Linux and Windows. Ruled out: checking only on Windows (a repo's folder would differ by OS, and the rule couldn't be tested on the POSIX CI); checking the joined path with `resolve()` (a UNC path makes Windows authenticate to the host, a recurring defect).
- Only origin-derived parts get the new check. A repo with no origin keeps naming its folder from its own name: a POSIX folder name may hold `:`, and Windows can't create a folder name with `\` or `:`, so nothing escapes that way.
- Platforms: Windows, macOS and Linux; the refusal is the same on each. No process is started beyond the existing `git remote get-url`.

## Acceptance criteria

- AC-001: an origin whose host or path part holds `\` or `:`, or is only dots and spaces (`git@host:D:/x`, `https://host/\\srv\share/x`, `https://host/a/..\..\x`, `https://host/a/.. /x`, `https://host/a/.../x`, `https://host/a:b/x`), is refused with one `error:` line that holds no part of the URL, and no drafts folder is named.

## Acceptance tests

| AC | Test | Run |
|---|---|---|
| AC-001 | tests/test_drafts.py › test_an_origin_that_could_leave_bug_hunter_on_windows_is_refused | `uv run pytest tests/test_drafts.py -k test_an_origin_that_could_leave_bug_hunter_on_windows_is_refused` |

## Must never break

- Every origin that named a folder before still names the same one: `tests/test_drafts.py › test_drafts_folder_of_good_origins_is_unchanged` (HTTPS, userinfo and port, SCP, ssh with port, `c#`, `a?b`, Azure).
- A repo with no origin names its folder from its own name: `tests/test_drafts.py › test_a_repo_with_no_origin_and_an_at_in_its_name_keeps_its_folder`.
- No credential reaches the folder name, and a refused origin's error never prints the URL: `test_no_credential_reaches_the_drafts_folder`, `test_a_bad_origin_error_never_prints_the_url`.

## Out of scope

- S2, git stderr quoting a remote in `throwaway.py` and `oracle.py`: the next change, `2026-12-14-s-git-stderr-remote`.
- Other characters Windows refuses in a folder name (`<>"|?*`): the folder can't be made, so `mkdir` fails; nothing escapes. `?` stays legal in SCP and ssh paths (pinned).
- A Windows-run test: there is no Windows machine (the owner deferred C4 for the same reason); the rule is platform-independent and tested on POSIX.

## Review

- **Fired and ran:** security, because risk is high; on opus. Code review didn't fire (no public surface); the owner chose security only (2026-12-14).
- **Verdicts:** `.sdlc/.work/findings/2026-12-14-s-windows-drafts-escape/security-r1.md` → FAIL — S1, S2; `security-r2.md` → PASS.
- **Fixed:** S1 (the check moved from `drafts_dir` into `_origin_parts`, so the good-origins pin covers it); S2 (the AC-001 test asserts the exact refusal line and cleans up in a `finally`; deviation logged, red re-proven at e7476de); N1 and N2 from round 2 (the refusal message names dot-and-space parts; the old check's comment speaks of the local name).
- **Tickets** (in `docs/sdlc/todo.md`): S3 (Windows folder collisions from trailing dots, spaces or case; the owner's call), S4 (a `C:\…` local-path origin refused rather than named locally), S5 (device names, unconfirmed without Windows).
