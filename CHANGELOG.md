# Changelog

## Unreleased

### Added

- **`/audit` stack coverage** ([change](docs/sdlc/changes/2026-11-23-l-audit-stack-coverage.md)). Checklists for React, TypeScript, Go, Rust, Python and PHP, and OWASP 2025 A04 and A06–A10 sections in `generic.md`. OSV-Scanner audits every lockfile it reads (dev-only packages left out, online or offline by the owner's choice, an empty config so the target's own `osv-scanner.toml` can't hide advisories); without it, npm and composer audit as before. Semgrep hits become per-part leads (`findings.py from-semgrep`) that an auditor must confirm with its own trace; `check --agent --leads` refuses a finding that rests on a lead without one. `findings.py from-osv-scanner --exit` refuses a failed run. An unrated advisory is high and a malicious-package (`MAL-`) advisory critical.
- **`/audit` ends with a deploy verdict** ([change](docs/sdlc/changes/2026-11-20-m-audit-verdict.md)). `REPORT.md` opens with **Blocked**, **Not verified** or **Safe to deploy**, computed by `findings.py report` from the findings, `scope.py`'s coverage facts, the run's facts and the re-check. Every coverage gap is named. Safe names the commit and date it covers.
- **Earlier findings are re-checked each run.** `findings.py earlier` lists them, a `finding-verifier` in re-check mode checks each, and `findings.py recheck` moves fixed ones to `audit/fixed/`. Committed secrets stay open until rotated.
- **`accepted.md`** beside `policy.md`: `- NN until YYYY-MM-DD: <reason>`, or `- NN rotated: <note>` for a secret.
- **Worth a look:** unconfirmed suspects are kept in `audit/unconfirmed/` (`findings.py suspects`) and listed without blocking.
- **OWASP Top 10 (2025)** category on each finding, and a per-category coverage table.
- **`secrets_scan.py --id-key`:** each secret gets an id keyed with a private random key, so it keeps its finding number when its line moves.
- **`scope.py --focus security`** reports `no_checklist` per part (React detected from `package.json`) and a `coverage` block.
- **`finding_v1.py departures --oracle <spec>`** ([change](docs/sdlc/changes/2026-11-22-m-replay-departure-tickets.md)). `/hunt` runs it before the cost question, so `departures.yaml` is checked exactly as `write` will read it.

### Changed

- **Shared contracts 1.5.0** ([change](docs/sdlc/changes/2026-12-22-s-contracts-1-5-0.md)), vendored byte-identical from product-rebuild 314daeb. `ACCEPT_LOGIN_<NAME>` (`username:password`) is the variable for a UI test that signs in through a form, and the bundle's secret scan no longer flags a key whose value is read from an `ACCEPT_` variable.
- **Shared contracts 1.4.0** ([change](docs/sdlc/changes/2026-12-22-s-contracts-1-4-0.md)), vendored byte-identical from product-rebuild 98aae30. An acceptance bundle may hold example addresses whose host is exactly `example.com`, `example.org` or `example.net`; every other URL is still an error.
- **Constitution 1.3.0:** Principle I allows unconfirmed suspicions outside the findings; the Audit Bar defines the verdict.
- **`findings.py report`** takes `--scope` and `--recheck`. Its `--meta` holds `secrets_scanned`, `audited`, `audit_failures` and `check_failed`; `skipped_parts`, `not_audited` and `dropped` are gone.
- **`findings.py next`** counts `audit/fixed/` too, so a number is never reused.
- **`finding_v1.py replay`** adds `"check": {"pointer", "value"}` to a failed value check ([change](docs/sdlc/changes/2026-11-22-m-replay-departure-tickets.md)). Departure matching uses only that value and the finding's runner, never contracts' wording, and only when the value really fails the last check. `replay` restores urllib's global opener.
- **`classify` and `write`** print a `warning:` for each `status: proposed` departure they skip. They refuse a departure ID that isn't `D-` plus 3 to 9 ASCII digits, without echoing it, and an `--oracle` that isn't a folder. Their error and warning lines escape control and format characters and stop at 500 characters.
- **Beside a reference, the proxy forwards only standard request headers** (the list is in `agents/bug-hunter.md`) and the account's own. It drops any other, such as `X-Forwarded-*`. The log names what it dropped, and the Report lists it.

### Fixed

- **The proxy's path check sees more spellings, refuses less and says why** ([change](docs/sdlc/changes/2026-12-19-l-q3-replay-departure-leftovers.md)). A `%` that only NFKC produces (`%ef%bc%85` is `％`, Latin-1 `%b2` is `²`) is decoded again, and so is a `%u` escape's low byte. A run of two or more dots counts as a segment unless a letter, digit, `_`, `-` or `~` touches it, so slash lookalikes and the Yen and Won signs end it. A single-dot segment (`/a/./b`, `/x/.;v=1`) now passes, and a `%uXXXX` escape is decoded the way IIS does it and then checked, so `%u0041` passes while `%u002e%u002e` is still refused. A refused path's 400 and its log entry name the reason.
- **A target can't end the hunter's draft heredoc early** ([change](docs/sdlc/changes/2026-12-20-m-q20-draft-heredoc-delimiter.md)). On a `--reference` run, `/hunt` gives each hunter its own end line from the new `drafts.py delimiter` (`BH_DRAFT_END_` and 16 random hex digits), so a `BH_DRAFT_END` line in a response no longer cuts the draft and runs the rest as commands. `drafts.py check` refuses either form.
- **`drafts.py check` refuses a draft holding a `BH_DRAFT_END` line.** Such a line ends the hunter's heredoc early; the check drops the cut draft, but can't undo what the hunter's shell already ran.
- **The leak scan decodes a draft once for both targets**, and a reference-mode `finding_v1.py write` renders the draft once.
- **The proxy refuses every spelling of a dot segment** ([change](docs/sdlc/changes/2026-11-22-m-replay-departure-tickets.md)). That covers:
  - repeated percent-encoding (`%252e%252e`);
  - `;`, `?` or `#` after the dots;
  - trailing dots or whitespace;
  - `%u` escapes, overlong UTF-8 (`%c0%ae`, `%e0%80%ae`), NUL and fullwidth dots.
- **`finding_v1.py`** gives one error line, never a traceback, for deeply nested JSON or YAML. It writes a finding whole or not at all.
- **`/audit` verdict follow-ups** ([change](docs/sdlc/changes/2026-11-22-m-audit-verdict-followups.md)):
  - The Accepted list shows each finding's current severity, and when a later run raised it.
  - A secret committed since its first sighting reads "(since committed)"; an advisory whose fix was released later stops saying "no fix known".
  - A local `.env` whose path git history holds counts as committed; one whose history git can't read (a shallow, partial or grafted clone, or a timeout) is a coverage gap, never "never committed".
  - npm advisories are one finding each, so `via`'s order can't change a number. Pre-id secrets pair one to one, never when accepted `rotated`, and one kept open by a same-shape sibling is never marked fixed.
  - `recheck` without `--repo` never fixes a local secret. `secret-id.key` works on filesystems without hard links.
  - Every git call the audit scripts make ignores inherited repo variables, can't use any transport (`GIT_ALLOW_PROTOCOL`), runs no lazy fetch, and times out; `scope.py` blanks the target's own filter drivers before `git status` and doesn't enter submodules, listing each as a gap. On git older than 2.31 or 2.45.1 those guards fail closed. PII inventory cells are escaped.
  - **New `findings.py seal`** and `--seal` on `recheck`, `dedupe` and `report`: `/audit` seals `accepted.md`, `policy.md` and the findings after your yes and refuses to write if an agent changed them during the run.
- **Live hunts: the proxy hides every address the draft check refuses** ([change](docs/sdlc/changes/2026-11-22-m-leak-scan-limits.md)):
  - The proxy's masker and `drafts.py check` share one set of address patterns (every IP spelling, loopback included), so an agent never sees a host spelling that would later get its finding refused. A dotted host inside a longer word is now masked too.
  - Links under any spelling of the target's host still go to the proxy's listener; a link followed by userinfo (`@`, as an entity or escape) or a non-ASCII letter is masked instead.
  - The check now finds zero-padded ports, zoned loopback (`[::1%25lo]`), IPv6 with its port unbracketed, mapped IPv4 (`::ffff:a00:1`), trailing-dot hosts, scheme characters glued before `http://`, and a letter of another script right after a host.
  - Login values: a `value` key before `name`, up to three attributes in between, `is **member**`; a non-session cookie's word value (`device=desktop`) counts only as a credential.
  - A failure message cut at 500 characters never keeps half a host or token; `browser.py` stays standalone.
  - `oracle.py` refuses a linked spec folder however its path is spelled (an 8.3 short name), and part files under a linked folder aren't read.
- **`/hunt --oracle` scoping and citations** ([change](docs/sdlc/changes/2026-11-22-m-oracle-tickets.md)):
  - `oracle.py scope` exits 1 when no feature has source files, as `scope.py` does.
  - A criterion whose story line changed since the lock (`text_sha256`) ranks at level 0.
  - Only commits that name a change file the way sdlc does (`Record: <change>`, `… (<change>)`) count, merge commits included.
  - A change file links criteria only from its Acceptance criteria.
  - File names git would quote now match.
  - Headings in code fences are skipped, struck-through criteria ignored, and standalone `AC-nnn` IDs read.
  - `scope.py`'s install warnings are printed.
  - History is read in three `git` calls.
  - Expected may cite `` `domain.md` §X `` or `domain.md, §X`; a bold or backticked `Oracle: spec-gap` counts; a spec-gap draft that cites a criterion or rule is a `build-defect`.

## 0.6.0 — 2026-11-17

Live targets can mint their own tokens. Short-lived bearer tokens no longer have to be pasted into `targets.json` before every `/hunt --target`.

### Added

- **A `refresh` command per target in `targets.json`** ([change](docs/sdlc/changes/2026-11-17-m-token-refresh.md)). Give a target `"refresh": ["python3", "mint.py"]`. The command prints the accounts as JSON in the same shape as `accounts`.
  - The proxy runs it at start, on `--check`, and when the target answers 401 to a request that used a minted account.
  - After a 401 it mints once and retries the request once, at most one mint every 30 s.
  - The command runs as an argument list with no shell, from the folder `targets.json` is in, with your environment, for at most 60 s. On timeout its process tree is stopped.
  - A bare program name is looked up on PATH only. A program found inside the hunted repo or the current folder is refused.
  - Minted values, and every value they replace, are masked in what agents see. Errors never repeat the command's output.

### Changed

- **The proxy log marks each request that used a budget slot with `"forwarded": true`.** `/hunt` lowers a restarted proxy's budget by these lines. Its clean-up list of writes now lists those noted `target unreachable` apart, as "may have reached the target; check", instead of leaving them out.

### Known issues

- `drafts.py check` and `finding_v1.py write` don't run the refresh command, so they can't look for minted tokens in a draft. The proxy's masking keeps those tokens away from agents.
- On Windows, a `.cmd` or `.bat` refresh program found on PATH runs through `cmd.exe`.

## 0.5.3 — 2026-11-16

The shared contracts move to 1.3.1, so `/hunt --oracle` runs on a product-rebuild workbench that has accepted an equivalence trace.

### Fixed

- **`/hunt --oracle` reads a departures registry with an accepted equivalence trace** ([#36](https://github.com/tammai/bug-hunter/issues/36), [change](docs/sdlc/changes/2026-11-16-s-gh-36-equiv-trace-departures.md)). Shared contracts 1.3.1, vendored from product-rebuild, accept the match rule `equiv-trace:<name>` that product-rebuild's `equiv.py accept` writes; before, `finding_v1.py` stopped with `unknown rule equiv-trace:…`. Such an entry never drops a finding.

## 0.5.2 — 2026-11-12

Every agent in a run copies one shared base clone. Since 0.5.0 an agent's repro could change that base and every later copy would run the change. The base is now sealed. Two Windows bugs are also fixed: copies read every text file, and clean left read-only folders behind.

### Fixed

- **A sealed base** ([change](docs/sdlc/changes/2026-11-09-m-scratch-tickets.md)).
  - `throwaway.py` seals the base it makes. `--base` refuses a base that changed after it was made, with one line telling you to make a new one: an edited, added or deleted file, a moved `HEAD` or ref, a hook, `core.hooksPath`, `core.fsmonitor` or any other text under `.git`, or a `.git`, pipe or device planted anywhere in the tree.
  - Git runs on the base only after its `.git` files and its tree match, so a planted `core.fsmonitor` or clean filter never runs. Config keys that name a command are refused outright.
- **`isolate.py --cache`** prints one `error:` line, not a traceback, when the cache's parent can't be searched or the marker is a link or folder.
- **`scratch.py clean`:**
  - It removes trees deeper than the default open-file and recursion limits.
  - It names the real reason when a folder can't be opened.
  - On Windows it no longer reports a top-level file that vanished mid-clean as an error.
- **Windows: a base no longer reads every text file on each copy** ([change](docs/sdlc/changes/2026-11-12-m-windows-seal-and-clean.md)). The clone now gets the caller's `core.autocrlf` and `core.eol`, so the checkout and the seal agree, and a plain `git status` in the base no longer gets it refused.
- **Windows: `scratch.py clean` removes read-only folders** such as Go's module cache. It never goes through a link or junction.
- **`throwaway.py` ignores the caller's `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE` and the other repo-locating variables.** If you ran it from inside another repo's git hook or alias, they sent the clone into that repo.

### Upgrading

A run folder made by an older version and resumed after upgrading has its base refused ("make a new base"). Start a new run. Drafts, `posted.json` and the drafts folder layout are unchanged.

## 0.5.1 — 2026-11-11

The shared contracts move to 1.3.0: a criterion's level 1 now needs a source, and the lock check enforces it. Nothing bug-hunter writes or reads changes.

### Changed

- **Shared contracts 1.3.0**, vendored byte-identical in `contracts/v1/` from product-rebuild. `check_lock` now reports an error for a criterion tagged `inferred` at level 1, and a new invalid fixture proves it in `vendor-check`; no field or format changes ([change](docs/sdlc/changes/2026-11-11-s-contracts-1-3-0.md)).
- **Shared contracts 1.2.0**, vendored byte-identical in `contracts/v1/` from product-rebuild. C3's level 1 now needs a SUPPORTED verdict, and an `[inferred]` criterion never reaches it by audit; no field or format changes, so findings and the scripts that read specs are unaffected ([change](docs/sdlc/changes/2026-11-11-s-contracts-1-2-0.md)).

## 0.5.0 — 2026-11-09

A multi-agent `/hunt` on a large repo left 18 GB of working files. A run now costs about one clone, one download cache and what each agent installs, and cleans up after itself ([change](docs/sdlc/changes/2026-11-07-l-lean-scratch.md)).

### Added

- **One run folder per run.** `scripts/scratch.py new` makes `<temp>/bug-hunter-XXXX` (mode 0700, marked), with a `cache/` and a `base/`. `/hunt` and `/audit` tell you what they are cleaning up and how much space it freed.
- **`scratch.py clean` and `sweep`.** `clean` removes a run, including read-only trees such as Go's module cache, and refuses anything that is not a folder it made. `sweep` removes leftovers of earlier runs (older than 12 hours by default) and lists younger ones as "may be in use"; both commands run it before the cost question. On Linux and macOS a clean never follows a link swapped in while it runs.
- **`throwaway.py --base <run>/base`** copies the run's one base clone with copy-on-write (`cp -c` on macOS, `--reflink=auto` on Linux, a plain copy elsewhere), and refuses a base it did not make for the same repo.
- **`isolate.py --cache <run>/cache`** shares the download caches of npm, pnpm, Yarn, uv, pip, Poetry, Composer, Go and Bundler across a run's agents. pnpm and uv clone or copy out of it, never hardlink.

### Changed

- **`/hunt` no longer writes drafts on its own.** After verifying it shows the table and asks "Fix these here, or save them as drafts to post?". Only a save writes into the drafts folder, so `/hunt-post` works as before on saved drafts. Unsaved drafts are lost when the session ends, and only saved drafts feed the known list. The drafts folder layout and the draft format are unchanged. With `--format finding-v1` nothing is asked.
- `throwaway.py` clones with `--depth 1`, so code under test that reads its own git history sees one commit.
- Each hunter, verifier and auditor removes its own `copy/` and `home/` before its final reply, and `reap.py` runs before every clean.
- Cargo, Bun, Gradle and Maven keep per-agent caches.

### Known issues

- On Windows, a folder swapped for a junction while `clean` runs is not guarded (`shutil.rmtree` works by path there). Junctions present before the clean are removed without being entered. The Windows-only tests are not run in CI.
- Review tickets left open: the base is writable and only its links are re-checked; a base's `.git` can point git elsewhere through text, not links; the `--cache` marker check can raise; a tree deeper than about 256 levels is left with an error (the marker stays, so a sweep finds it).

## 0.4.0 — 2026-11-09

bug-hunter for rebuilds: a hunt judged against the spec and a running reference, browser repros, and routable findings ([spec](docs/specs/rebuild-upgrade/04-bug-hunter.md), parts 1–5). Every new behaviour is behind a flag: without `--format finding-v1`, `--oracle`, `--reference`, `--browser`, `--yes`, `--budget` or `--cost-log`, `/hunt` behaves as in 0.3.3. Change records: [part 1](docs/sdlc/changes/2026-11-08-m-finding-v1-budget.md), [part 2](docs/sdlc/changes/2026-11-08-m-oracle-scoping.md), [part 3](docs/sdlc/changes/2026-11-08-m-reference-classify.md), [review follow-ups](docs/sdlc/changes/2026-11-08-m-review-followups.md), [part 4](docs/sdlc/changes/2026-11-08-m-browser-mode.md), [part 5](docs/sdlc/changes/2026-11-08-m-departures.md).

### Added

- **Shared contracts v1.** Contracts 1.1.1 vendored byte-identical in `contracts/v1/`, with a test that runs `vendor-check`.
- **`/hunt --format finding-v1 --out <dir>`** writes each verified bug as a contracts C6 finding (`BH-NNNN.json`, `scripts/finding_v1.py`) instead of a draft. A local repro uses bug-hunter's own `cli` shape (README).
- **`/hunt --yes --budget <tokens>`** runs without the cost question when an orchestrator approved a budget, starting hunters only while their worst case fits.
- **`/hunt --cost-log <file>`** appends one contracts C7 line per hunter and verifier (`scripts/cost_log.py`).
- **`/hunt --oracle <spec>`** hunts a rebuild against its spec: one part per feature (story, cited `domain.md` rules, operations, source files from the sdlc records), riskiest first (criteria below level 2, changed lines, failure modes), with Expected citing a criterion or rule and uncovered bugs kept as spec-gap candidates (`scripts/oracle.py`, `drafts.py check --oracle`, `finding_v1.py write --oracle`).
- **`/hunt --target <rebuild> --reference <reference> --format finding-v1`** checks a rebuild against its running reference. The proxy serves both, each on its own loopback listener (`$BASE`, `$REF_BASE`), masking both targets' logins and addresses on each, with one request budget. Hunters and verifiers run every repro against both. The repro is a contracts C4 HTTP replay that `finding_v1.py replay` runs against one base. `finding_v1.py classify` sets each finding's class from the two results by script: `build-defect`, `reference-defect`, `spec-gap`, `accepted-departure`, `environment` or `flaky`. A `Defect: yes` line, confirmed by the verifier, marks behaviour that is wrong on its own. `drafts.py check --reference` also hides the reference's host and logins.
- **`departures.yaml` is read with `--oracle`** (contracts C5). A finding is `accepted-departure` (route `drop`, with the departure ID) when a decided entry in its scope (`criteria`, else `features`) has an `http` match item on the pointer of the repro's last check whose rule the rebuild's value satisfies, the reference doesn't fail the same way and the draft has no `Defect: yes`. An invalid or linked registry stops the run; a proposed entry is a warning and is never matched. bug-hunter never writes the registry; it proposes a departure in a finding (`propose_departure`).
- **`/hunt --target <name> --browser`** hunts UI parts in a real browser. Each bug is proven as one Playwright test, run with the repo's own locked `@playwright/test` through the proxy (`scripts/browser.py run`, never `npx`).
  - `scope.py --live --browser` reports whether browser mode is available and why not (`browser.py detect`), and gives UI parts the new `edge-inputs/web-ui.md` list.
  - `isolate.py --browser` keeps the installed browsers readable and turns off downloads.
  - finding-v1 takes a `{"runner": "playwright", "test": …}` repro, classified like an HTTP one under `--reference`.
- Fixtures: a rebuild + reference pair in `tests/fixtures/reference-pair/` (planted build defect, shared reference defect, departure, spec gap) and a browser app with a planted double-submit bug in `tests/fixtures/browser-app/`.

### Changed

- **The proxy marks its own refusals.** Every refusal `live_proxy.py` answers itself (400, 403, 411, 429, 502, and http.server's own 414, 431 and 501) carries `X-Bug-Hunter-Refused: 1`, and the same header from a target is dropped, so a replay tells "not run" apart from the target's own error.
- **The proxy serves an absolute-form request to its own listener**, which is how a browser talks to its proxy, and logs a refused one to another origin.
- **A verified finding whose fresh replay passes is `flaky`** (routed to the orchestrator), never dropped.
- **`--reference` must be another origin.** The same scheme, host and port as `--target` is refused even with a different base path.
- **`finding_v1.py write --target <name> --ref-target <name>`** refuses a finding whose results or draft show either target's host or a login, the same check drafts get.

### Fixed

- **`oracle.py scope --live`** keeps only features whose files define HTTP routes, and exits 1 when none do, as `scope.py --live` does.
- **`oracle.py` reads no spec or repo file through a symlink**, so a hunted repo can't bring a file from outside it into a hunter's brief.
- **A Python standard-library server is found by `--live`.** A `BaseHTTPRequestHandler` subclass with a `do_GET`/`do_POST`/… method counts as serving HTTP routes, so `/hunt --target` hunts it; a `do_` method on any other class doesn't. Found preparing the live run ([change record](docs/sdlc/changes/2026-11-09-s-release-rc1.md)).
- **A reproduced draft was dropped when a login value is a common word.** `drafts.py check` refused any draft that mentioned a login piece of 6 or more characters, so with an account sent as `Authorization: Bearer member`, every draft saying "member" failed with "holds a login value of account member", and a real finding was lost (found in the 0.4.0-rc.1 smoke test, S-51). A word-like piece (lowercase or Capitalized letters with up to 3 trailing digits, 6–15 characters) now counts only as a credential: after an auth scheme (`Bearer member`), or after a field or flag whose name holds the account's header or cookie name or a credential word (`access_token`, `--password`, `X-Auth-Token`, `"newPassword":`). The full header value and any secret-looking piece, mixed-case tokens included, still count anywhere. The proxy's response masking is unchanged. [Change record](docs/sdlc/changes/2026-11-09-s-login-word.md).

### Removed

- **`finding_v1.py --departure <ID>`**, an unreleased stand-in from part 3: the ID comes from `departures.yaml`.

### Known issues

- **Windows:** 17 tests fail on Windows only (`.sdlc/baseline.md`); none is on the `/hunt` or `/audit` command path. Linux CI is the reference. A symlink test skips on Windows accounts that can't create links.
- **Departure matching** reads the rebuild's value back from the contracts' failure message, so it depends on that wording (with `replay`'s use of contracts' private runner, ticket S2-7); a message cut at 500 characters never matches, and browser, cli and maestro repros are never matched (human-only).
- **No live `--oracle --reference` run yet.** The rebuild + reference fixture pair is classified correctly in pytest (build defect, reference defect, spec gap, accepted departure), but a live `/hunt --oracle --reference` with real agents was skipped for this release by the owner's decision; the first one will be on the owner's first real rebuild.
- **Browser mode with `--oracle`** isn't applied yet (`oracle.py` has no `--browser`); `/hunt` says so.
- **Leak check for word-like logins (S-51 tickets, `docs/sdlc/todo.md`):** a word with a second word between field and value is missed (`<input name="password" value="member">`, `{"name":"token","value":"member"}`, `the password is member`); a lowercase-only random token of 6–15 letters counts only in credential context; and rare prose is still refused, the safe side (`Auth: member`, `a bearer member` for a Bearer account).
- **Review tickets** are listed in each part's change file and in `docs/sdlc/todo.md`: the `oracle.py` citation and scope edge cases, the leak scan's known limits (a protocol-relative `//plainname`, rare address spellings), an allow-list of forwarded headers, and test-suite tidy-ups.

## 0.3.3 — 2026-11-08

### Fixed

- **0.3.2: a hunter's fresh-copy re-run fails on Linux.** Since 0.3.2 every agent call starts inside its copy, so the step that deletes and rebuilds the copy ran from a folder that no longer existed, and `throwaway.py`'s `git clone` failed (`getcwd() failed`). `throwaway.py` now runs git from the system temp folder, and takes relative paths as before. Windows (Git Bash) was not affected.

## 0.3.2 — 2026-11-08

First live validation. bug-hunter ran 18 times (`/hunt` on a Python CLI, a Node/TS service and a Go module, `/hunt --target` on a running HTTP service, `/audit` on an Express API), and every defect those runs found in bug-hunter itself is fixed here, each test first. The runs are recorded in [knowledge/runs/](knowledge/runs/); the change record is [docs/sdlc/changes/2026-11-08-m-b0-live-validation.md](docs/sdlc/changes/2026-11-08-m-b0-live-validation.md).

### Fixed

- **`--max` picks the parts that matter.** `/audit` ranks parts by their strongest security keyword (identity and money, then entry points, then data and config), so `--max 2` audits auth code instead of jest config; `author` no longer counts as `auth`. Plain `/hunt` puts parts made only of build or docs tooling (`setup.py`, `*.config.ts`, `docs/`) last.
- **Proven bugs are no longer dropped by the format check.** `drafts.py` and `findings.py` read code blocks as CommonMark does, so a Python traceback's indented `~~~~^^^^` line no longer ends the block.
- **Audit findings must cite real lines in the repo.** `findings.py check --repo` drops a finding whose Where cites a path outside the repo, a missing file or a line past the end; `dedupe --repo` matches absolute and relative citations of the same line. Both decide from the path's text before touching the disk, and name a bad citation by position, never by its text.
- **Drafts can't carry your account name.** `drafts.py check` rejects a draft containing your home folder's path.
- **Servers agents start are stopped.** The isolation prefix records every background job and the processes under it; the new `scripts/reap.py` stops them before `/hunt` and `/audit` delete their scratch folder, including a program started under a subshell (`cmd && prog &`). It never runs a `ps` or `kill` from the target repo's folder.
- **Agents can't write into the target repo by accident.** Every agent call starts inside the agent's own copy.
- **Verifiers vouch only for what they ran.** `repro-verifier` fails a draft that claims a wrong behaviour no step shows; `finding-verifier` rejects a citation whose line holds other code, even one line off.

### Known issues

- **PID reuse (ticket S4):** a PID recorded in `bg.pids` can be reused by an unrelated process of yours before `reap.py` runs, which would then stop it and the processes under it.
- **Cost preview units:** the preview's "about 100k tokens per hunter" matches fresh tokens (input, output, cache writes), not processed tokens, which ran 3–18× higher with cache reads. Per-run cost logging comes in 0.4 (`cost.jsonl`).
- **Linux and macOS:** the new tests (`tests/test_reap.py`, the new cases in `tests/test_isolate.py`, the citation tests in `tests/test_findings.py`) were run only on Windows (Git Bash) before this release; CI on Linux runs them with this tag.
- A live hunt (`--target`) drops a bug the hunter can show only offline; rerun `/hunt` without `--target` to have it verified.

## 0.3.1 and earlier

See the [GitHub releases](https://github.com/tammai/bug-hunter/releases).
