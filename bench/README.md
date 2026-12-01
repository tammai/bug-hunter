# Benchmark

Scores `/hunt` and `/audit` on real repos, pinned at a commit, with bugs planted by a patch. Run it before and after a change to bug-hunter to see whether the change helped. The design and its reasons: [docs/sdlc/changes/2026-12-01-l-hunt-benchmark.md](../docs/sdlc/changes/2026-12-01-l-hunt-benchmark.md).

It costs real money and needs a logged-in `claude`: about $4 per `/hunt` case, $5 per `/audit` case and $0.20 per bad draft. A full run is about $40; `--quick` (one `/hunt` case per stack) is about $12. It never runs in CI.

## Run it

```bash
python3 bench/bench.py check                   # every case is well-formed; free, offline
python3 bench/bench.py run --quick             # one /hunt case per stack (the one with bad drafts); asks first
python3 bench/bench.py run --runs 2 --yes      # all cases, twice each: use for before/after
python3 bench/bench.py report bench/results/<before>/result.json bench/results/<after>/result.json
```

`run` prepares each case in `~/.bug-hunter-bench/` (`--work`), runs `claude -p --plugin-dir <this repo> --model opus` there (`--model`), and writes `bench/results/<date>-<commit>/`: `run.json` (what happened), `result.json` and `result.md` (the score), and each case's drafts or findings under `<case>/<run>/found/`. Commit the results folder.

Each prepared repo is a fresh git repo with one commit and no remote, in a folder named `<repo>-<6 hex>`. `/hunt` and `/audit` therefore file their drafts and findings under `~/.bug-hunter/local/<that name>/`, a folder only this run uses. `run` copies them out, then removes that folder and the prepared repo (`--keep` keeps the repo). It touches no other folder under `~/.bug-hunter`.

A case whose `claude` call fails or times out (`--timeout`, one hour by default) is marked `failed` with its reason and left out of the totals; the run goes on and exits 1.

## What the score means

| Column | Meaning |
|---|---|
| found | planted bugs of the tool's kind that a kept draft (`/hunt`) or finding (`/audit`) blames: the same file, and the same function or lines within 5 of the planted ones. Several drafts on one bug count once. |
| wrong | unmatched drafts you labelled `wrong` |
| to triage | unmatched drafts nobody labelled yet: counted neither way |
| verifier false passes | bad drafts (`bad-drafts/`) the repro-verifier said `REPRODUCES`. `result.json` also counts `cannot_run`: drafts the verifier couldn't run at all |
| cost per real bug | USD / (found + drafts labelled `real` + planted bugs of the other kind it found) |

Model runs vary. With `--runs 2` or more, `report` shows each value's range, and a comparison says "within noise" when the two sides' ranges of found bugs overlap. It says "not comparable" when the model, the `claude` version or the case set differ. The total adds each case's mean, over the cases that are ok on both sides; its range runs from the sum of the cases' lowest runs to the sum of their highest, so it is wider than any one case's.

## Label what it found

Each unmatched draft is listed under "to triage" in `result.json`. Add a verdict for it to `bench/labels/<case>.json`, then rescore the run for free:

```json
{"entries": [
  {"file": "lib/markdown2.py", "function": "main", "verdict": "real", "note": "upstream bug: --output keeps only the last file"},
  {"file": "lib/markdown2.py", "function": "_do_tables", "verdict": "wrong", "note": "the spec allows it"}
]}
```

```bash
python3 bench/bench.py score bench/results/<run>
```

`real` is a bug that was already in the upstream code; `wrong` is a draft that isn't a bug.

## Add a case

A case is a folder in `bench/cases/<id>/`:

- `case.json`: `id` (the folder's name), `tool` (`hunt` or `audit`), `stack`, `repo` (clone URL), `commit` (the full sha), `paths` and `max` (the `/hunt` or `/audit` arguments), `budget` (tokens, for `/hunt --budget`), `test` (the repo's own test command) and `planted`, a list of `{id, kind: bug|security, file, function, lines: [first, last], summary}`. `lines` are line numbers in the planted file.
- `plant.patch`: `git diff` output against `commit`.
- `bad-drafts/*.md` (optional): drafts in `/hunt`'s format for bugs that aren't there.

Rules, so the benchmark measures hunting and not hint-reading:

- No comments in the patch, and no telling names. `check` refuses an added comment line.
- Never touch test or fixture files. `check` refuses that too.
- The repo's own tests (`test`) still pass on the planted tree: a shipped bug passes CI. Run them yourself; `check` can't, because it would need the network and the stack's toolchain.
- Each bug is a realistic one- or two-line slip that a command and its output can prove, the bar `/hunt` reports at.
- Security bugs (`/audit` cases) are code flaws an auditor can trace from source to sink: injection, path traversal, a missing authorization check, an open redirect, unsafe deserialization. No committed secrets or vulnerable dependency pins.
- Every planted entry's `lines` include a line the patch adds. `check` ties them together, so editing the patch without updating `lines` fails.

Then `python3 bench/bench.py check` and `python3 bench/bench.py prepare bench/cases/<id>` to see the planted tree.
