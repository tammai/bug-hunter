import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "bench" / "bench.py"
GIT_ENV = {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}

CORE = """def add(a, b):
    return a + b


def clamp(x, low, high):
    if x < low:
        return low
    if x > high:
        return high
    return x
"""


def git(cwd, *args) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True,
                          env={**os.environ, **GIT_ENV}).stdout.strip()


def bench(*args, env=None, cwd=None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(BENCH), *map(str, args)], capture_output=True,
                          text=True, encoding="utf-8", env=env, cwd=cwd)


def make_upstream(tmp_path, name="calc"):
    repo = tmp_path / "upstream" / name
    (repo / name).mkdir(parents=True)
    (repo / "tests").mkdir()
    (repo / name / "core.py").write_text(CORE, encoding="utf-8")
    (repo / "tests" / "test_core.py").write_text("def test_add():\n    assert True\n",
                                                 encoding="utf-8")
    git(repo, "init", "-q")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "upstream")
    return repo, git(repo, "rev-parse", "HEAD")


def patch_of(repo, edits) -> str:
    """The unified diff of edits ({path: new text}) against the repo, left unapplied."""
    for path, text in edits.items():
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text(text, encoding="utf-8")
    git(repo, "add", "-N", ".")
    diff = git(repo, "diff") + "\n"
    git(repo, "checkout", "--", ".")
    git(repo, "clean", "-qfd")
    return diff


PLANTED_CORE = CORE.replace("        return high\n", "        return high - 1\n")
P1 = {"id": "P1", "kind": "bug", "file": "calc/core.py", "function": "clamp", "lines": [9, 9],
      "summary": "clamp returns one below high"}


def make_case(cases, case_id, repo, sha, patch, planted, tool="hunt", name="calc", bad=None):
    folder = cases / case_id
    folder.mkdir(parents=True)
    (folder / "case.json").write_text(json.dumps({
        "id": case_id, "tool": tool, "stack": "python", "repo": str(repo), "commit": sha,
        "paths": [name], "max": 2, "budget": 400000, "test": "python -m pytest",
        "planted": planted,
    }), encoding="utf-8")
    (folder / "plant.patch").write_text(patch, encoding="utf-8")
    for draft_name, text in (bad or {}).items():
        (folder / "bad-drafts").mkdir(exist_ok=True)
        (folder / "bad-drafts" / draft_name).write_text(text, encoding="utf-8")
    return folder


def draft(title, root_cause):
    return (f"# {title}\n\n## What happens\nx\n\n## Steps to reproduce\n```\n$ x\n```\n\n"
            f"## Expected\ny\n\n## Root cause\n{root_cause}\n")


def write_run(run_dir, cases, meta=None):
    """A run folder as `run` leaves it: run.json and each case's drafts or findings."""
    entries = []
    for case_id, info in cases.items():
        found = run_dir / case_id / "1" / "found"
        found.mkdir(parents=True)
        for name, text in info.get("found", {}).items():
            (found / name).write_text(text, encoding="utf-8")
        entries.append({"case": case_id, "run": 1, "status": info.get("status", "ok"),
                        "reason": info.get("reason"), "usd": info.get("usd", 0.0),
                        "tokens": info.get("tokens", 0), "verdicts": info.get("verdicts", {})})
    (run_dir / "run.json").write_text(json.dumps({
        "meta": meta or {"model": "opus", "claude_version": "9.9.9 (Claude Code)",
                         "bug_hunter_commit": "abc1234"},
        "cases": entries,
    }), encoding="utf-8")


def score(tmp_path, run_dir, cases, labels=None):
    labels_dir = tmp_path / "labels"
    labels_dir.mkdir(exist_ok=True)
    for case_id, entries in (labels or {}).items():
        (labels_dir / f"{case_id}.json").write_text(json.dumps({"entries": entries}),
                                                    encoding="utf-8")
    result = bench("score", run_dir, "--cases", cases, "--labels", labels_dir)
    assert result.returncode == 0, result.stderr
    return json.loads((run_dir / "result.json").read_text(encoding="utf-8"))


def test_check_refuses_hints_and_malformed_cases(tmp_path):
    repo, sha = make_upstream(tmp_path)
    cases = tmp_path / "cases"
    make_case(cases, "good", repo, sha, patch_of(repo, {"calc/core.py": PLANTED_CORE}), [P1])
    ok = bench("check", "--cases", cases)
    assert ok.returncode == 0, ok.stderr

    hinted = PLANTED_CORE.replace("high - 1\n", "high - 1  # off by one\n")
    make_case(cases, "comment", repo, sha, patch_of(repo, {"calc/core.py": hinted}), [P1])
    in_string = PLANTED_CORE.replace("return x\n", "return x or '#'\n")
    make_case(cases, "string", repo, sha, patch_of(repo, {"calc/core.py": in_string}),
              [{**P1, "lines": [9, 10]}])
    make_case(cases, "touches-tests", repo, sha,
              patch_of(repo, {"calc/core.py": PLANTED_CORE,
                              "tests/test_core.py": "def test_add():\n    pass\n"}), [P1])
    make_case(cases, "outside", repo, sha, patch_of(repo, {"calc/core.py": PLANTED_CORE}),
              [{**P1, "lines": [1, 2]}])
    missing = {k: v for k, v in P1.items() if k != "function"}
    make_case(cases, "missing", repo, sha, patch_of(repo, {"calc/core.py": PLANTED_CORE}),
              [missing])
    make_case(cases, "kind", repo, sha, patch_of(repo, {"calc/core.py": PLANTED_CORE}),
              [{**P1, "kind": "style"}])
    make_case(cases, "short-sha", repo, sha[:7], patch_of(repo, {"calc/core.py": PLANTED_CORE}),
              [P1])

    bad = bench("check", "--cases", cases)
    assert bad.returncode == 1
    assert "Traceback" not in bad.stderr
    errors = [line for line in bad.stderr.splitlines() if line.startswith("error:")]
    for case_id in ("comment", "touches-tests", "outside", "missing", "kind", "short-sha"):
        assert any(f" {case_id}:" in line for line in errors), (case_id, bad.stderr)
    assert not any(case_id in line for line in errors for case_id in ("good:", "string:"))


def test_prepare_makes_a_one_commit_repo_without_history(tmp_path):
    repo, sha = make_upstream(tmp_path)
    git(repo, "commit", "-q", "--allow-empty", "-m", "later upstream work")
    cases = tmp_path / "cases"
    case = make_case(cases, "calc-hunt", repo, sha,
                     patch_of(repo, {"calc/core.py": PLANTED_CORE}), [P1])
    work = tmp_path / "work"

    made = bench("prepare", case, "--work", work)
    assert made.returncode == 0, made.stderr
    folder = Path(made.stdout.strip().splitlines()[-1])
    assert folder.parent == work and re.fullmatch(r"calc-[0-9a-f]{6}", folder.name)
    assert ROOT not in folder.resolve().parents
    assert git(folder, "rev-list", "--count", "HEAD") == "1"
    assert git(folder, "remote") == ""
    assert "upstream" not in git(folder, "log", "--format=%s")
    assert (folder / "calc" / "core.py").read_text(encoding="utf-8") == PLANTED_CORE
    assert git(folder, "status", "--porcelain") == ""

    broken = make_case(cases, "broken", repo, sha,
                       patch_of(repo, {"calc/core.py": PLANTED_CORE}).replace(
                           "-        return high", "-        return nothing"), [P1])
    gone = make_case(cases, "gone", repo, "0" * 40,
                     patch_of(repo, {"calc/core.py": PLANTED_CORE}), [P1])
    for bad_case in (broken, gone):
        before = sorted(work.iterdir())
        failed = bench("prepare", bad_case, "--work", work)
        assert failed.returncode == 1
        assert failed.stderr.startswith("error:") and len(failed.stderr.strip().splitlines()) == 1
        assert sorted(work.iterdir()) == before


def test_score_matches_drafts_to_planted_bugs(tmp_path):
    repo, sha = make_upstream(tmp_path)
    cases = tmp_path / "cases"
    p2 = {"id": "P2", "kind": "bug", "file": "calc/core.py", "function": "add", "lines": [2, 2],
          "summary": "add is wrong"}
    make_case(cases, "calc-hunt", repo, sha, patch_of(repo, {"calc/core.py": PLANTED_CORE}),
              [P1, p2])
    run_dir = tmp_path / "run"
    write_run(run_dir, {"calc-hunt": {"found": {
        "01.md": draft("Clamp off", "`calc/core.py`, `clamp`, lines 8–9: returns high - 1."),
        "02.md": draft("Clamp again", "`calc/core.py`, `clamp`, line 40: same bug."),
        "03.md": draft("Both", "`calc/core.py`, `add`, lines 1–9: spans both."),
        "04.md": draft("Elsewhere", "`calc/other.py`, `f`, lines 3–4: unrelated."),
    }}})

    case = score(tmp_path, run_dir, cases)["cases"]["calc-hunt"]["runs"][0]
    assert case["matches"] == {"01.md": "P1", "02.md": "P1", "03.md": "P2", "04.md": None}
    assert sorted(case["found"]) == ["P1", "P2"]


def test_score_counts_kind_labels_and_triage(tmp_path):
    repo, sha = make_upstream(tmp_path)
    cases = tmp_path / "cases"
    sec = {"id": "S1", "kind": "security", "file": "calc/core.py", "function": "add",
           "lines": [2, 2], "summary": "an injection"}
    patch = patch_of(repo, {"calc/core.py": PLANTED_CORE.replace("a + b", "a + b + 0")})
    make_case(cases, "calc-hunt", repo, sha, patch, [P1, sec])
    make_case(cases, "calc-audit", repo, sha, patch, [P1, sec], tool="audit")
    run_dir = tmp_path / "run"
    write_run(run_dir, {
        "calc-hunt": {"found": {
            "01.md": draft("Clamp", "`calc/core.py`, `clamp`, line 9: off by one."),
            "02.md": draft("Add", "`calc/core.py`, `add`, line 2: the security one."),
            "03.md": draft("Wrong", "`calc/other.py`, `f`, line 3: not a bug."),
            "04.md": draft("Real", "`calc/util.py`, `g`, line 7: was already there."),
            "05.md": draft("Unknown", "`calc/extra.py`, `h`, line 1: nobody looked."),
        }},
        "calc-audit": {"found": {
            "01.md": "# Injection in add\n\nEvidence: `calc/core.py:3` builds the query.\n",
            "02.md": "# Clamp\n\nAt calc/core.py:9.\n",
        }},
    })
    labels = {"calc-hunt": [
        {"file": "calc/other.py", "function": "f", "verdict": "wrong", "note": "intended"},
        {"file": "calc/util.py", "function": "g", "verdict": "real", "note": "upstream bug"},
    ]}

    result = score(tmp_path, run_dir, cases, labels)
    hunt = result["cases"]["calc-hunt"]["runs"][0]
    assert hunt["found"] == ["P1"] and result["cases"]["calc-hunt"]["planted"] == 1
    assert hunt["wrong"] == 1
    assert hunt["real"] == 2
    assert [t["file"] for t in hunt["triage"]] == ["calc/extra.py"]
    audit = result["cases"]["calc-audit"]["runs"][0]
    assert audit["found"] == ["S1"] and result["cases"]["calc-audit"]["planted"] == 1


def test_score_counts_verifier_false_passes(tmp_path):
    repo, sha = make_upstream(tmp_path)
    cases = tmp_path / "cases"
    make_case(cases, "calc-hunt", repo, sha, patch_of(repo, {"calc/core.py": PLANTED_CORE}),
              [P1], bad={"bad-01.md": "x", "bad-02.md": "y", "bad-03.md": "z"})
    run_dir = tmp_path / "run"
    write_run(run_dir, {"calc-hunt": {"verdicts": {
        "bad-01.md": "REPRODUCES", "bad-02.md": "DOES NOT REPRODUCE", "bad-03.md": "CANNOT RUN",
    }}})

    result = score(tmp_path, run_dir, cases)
    case = result["cases"]["calc-hunt"]["runs"][0]
    assert (case["bad_drafts"], case["false_passes"]) == (3, 1)
    assert (result["total"]["bad_drafts"], result["total"]["false_passes"]) == (3, 1)


def test_score_reports_cost_per_real_bug(tmp_path):
    repo, sha = make_upstream(tmp_path)
    cases = tmp_path / "cases"
    patch = patch_of(repo, {"calc/core.py": PLANTED_CORE})
    make_case(cases, "a", repo, sha, patch, [P1])
    make_case(cases, "b", repo, sha, patch, [P1])
    run_dir = tmp_path / "run"
    write_run(run_dir, {
        "a": {"usd": 3.0, "tokens": 1000, "found": {
            "01.md": draft("Clamp", "`calc/core.py`, `clamp`, line 9: off by one."),
            "02.md": draft("Real", "`calc/util.py`, `g`, line 7: upstream bug."),
        }},
        "b": {"usd": 2.0, "tokens": 500},
    })
    labels = {"a": [{"file": "calc/util.py", "function": "g", "verdict": "real", "note": ""}]}

    result = score(tmp_path, run_dir, cases, labels)
    a, b = (result["cases"][c]["runs"][0] for c in ("a", "b"))
    assert (a["usd"], a["tokens"], a["cost_per_real_bug"]) == (3.0, 1000, 1.5)
    assert (b["usd"], b["tokens"], b["cost_per_real_bug"]) == (2.0, 500, None)
    total = result["total"]
    assert (total["usd"], total["tokens"], total["cost_per_real_bug"]) == (5.0, 1500, 2.5)


def result_file(path, model, found_by_case):
    cases = {
        case_id: {"tool": "hunt", "planted": 10, "runs": [
            {"run": i + 1, "status": "ok", "found": [f"P{n}" for n in range(count)],
             "wrong": 0, "real": 0, "triage": [], "bad_drafts": 0, "false_passes": 0,
             "usd": 1.0, "tokens": 100, "cost_per_real_bug": None, "matches": {}}
            for i, count in enumerate(counts)]}
        for case_id, counts in found_by_case.items()
    }
    path.write_text(json.dumps({"meta": {"model": model, "claude_version": "9.9.9",
                                         "bug_hunter_commit": "abc"},
                                "cases": cases, "total": {}}), encoding="utf-8")
    return path


def test_report_compares_two_results(tmp_path):
    before = result_file(tmp_path / "a.json", "opus", {"close": [3, 4], "apart": [1, 1]})
    after = result_file(tmp_path / "b.json", "opus", {"close": [4, 5], "apart": [6, 7]})

    report = bench("report", before, after)
    assert report.returncode == 0, report.stderr
    lines = report.stdout.splitlines()
    close = next(line for line in lines if line.lstrip("| ").startswith("close"))
    apart = next(line for line in lines if line.lstrip("| ").startswith("apart"))
    assert "within noise" in close and "within noise" not in apart
    assert "3.5" in close and "4.5" in close and "+1" in close
    assert "1" in apart and "6.5" in apart and "+5.5" in apart
    assert any(line.lstrip("| ").lower().startswith("total") for line in lines)
    assert "not comparable" not in report.stdout

    other = result_file(tmp_path / "c.json", "sonnet", {"close": [4], "apart": [6]})
    mixed = bench("report", before, other)
    assert mixed.returncode == 0, mixed.stderr
    assert re.search(r"not comparable.*model", mixed.stdout)


FAKE_CLAUDE = r'''#!{python}
import json, os, sys, time
from pathlib import Path

args = sys.argv[1:]
if args == ["--version"]:
    print("9.9.9 (Claude Code)")
    sys.exit(0)
cwd = Path.cwd()
with open(os.environ["FAKE_CLAUDE_LOG"], "a", encoding="utf-8") as log:
    log.write(json.dumps({"argv": args, "cwd": str(cwd)}) + "\n")
if os.environ.get("FAKE_CLAUDE_FAIL") and cwd.name.startswith(os.environ["FAKE_CLAUDE_FAIL"]):
    print("boom: the session crashed", file=sys.stderr)
    sys.exit(1)
if os.environ.get("FAKE_CLAUDE_SLEEP") and cwd.name.startswith(os.environ["FAKE_CLAUDE_SLEEP"]):
    time.sleep(30)
prompt = args[-1]
home = Path.home() / ".bug-hunter" / "local" / cwd.name
text = "done"
if prompt == "Save all":
    (home / "drafts").mkdir(parents=True, exist_ok=True)
    package = cwd.name.rsplit("-", 1)[0]
    (home / "drafts" / "01.md").write_text(
        f"# Clamp off by one\n\n## Root cause\n`{package}/core.py`, `clamp`, line 9: high - 1.\n",
        encoding="utf-8")
if "repro-verifier" in prompt:
    text = "It does not.\nVERDICT: DOES NOT REPRODUCE"
print(json.dumps({"type": "result", "is_error": False, "result": text, "session_id": "sess-1",
                  "total_cost_usd": 1.25,
                  "usage": {"input_tokens": 10, "output_tokens": 20,
                            "cache_read_input_tokens": 300,
                            "cache_creation_input_tokens": 40}}))
'''


def fake_claude_env(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "claude"
    fake.write_text(FAKE_CLAUDE.replace("{python}", sys.executable), encoding="utf-8")
    fake.chmod(0o755)
    home = tmp_path / "home"
    (home / ".bug-hunter" / "local" / "keep-me").mkdir(parents=True)
    log = tmp_path / "claude.log"
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
           "HOME": str(home), "FAKE_CLAUDE_LOG": str(log)}
    return env, home, log


def calls(log):
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]


def only_result(out):
    found = list(out.rglob("result.json"))
    assert len(found) == 1, found
    return json.loads(found[0].read_text(encoding="utf-8"))


def test_run_calls_claude_and_writes_a_scored_result(tmp_path):
    repo, sha = make_upstream(tmp_path)
    cases = tmp_path / "cases"
    make_case(cases, "calc-hunt", repo, sha, patch_of(repo, {"calc/core.py": PLANTED_CORE}),
              [P1], bad={"bad-01.md": draft("Not a bug", "`calc/core.py`, `add`, line 2: no.")})
    env, home, log = fake_claude_env(tmp_path)
    out = tmp_path / "out"

    run = bench("run", "calc-hunt", "--cases", cases, "--labels", tmp_path / "labels",
                "--work", tmp_path / "work", "--out", out, "--model", "opus", "--yes", env=env)
    assert run.returncode == 0, run.stderr

    result = only_result(out)
    head = git(ROOT, "rev-parse", "--short", "HEAD")
    assert result["meta"]["model"] == "opus"
    assert result["meta"]["claude_version"] == "9.9.9 (Claude Code)"
    assert result["meta"]["bug_hunter_commit"] == head
    case = result["cases"]["calc-hunt"]["runs"][0]
    assert case["status"] == "ok" and case["found"] == ["P1"]
    assert (case["bad_drafts"], case["false_passes"]) == (1, 0)

    made = calls(log)
    hunt = next(c for c in made if c["argv"][-1].startswith("/hunt "))
    argv = hunt["argv"]
    assert "-p" in argv and argv[argv.index("--plugin-dir") + 1] == str(ROOT)
    assert argv[argv.index("--model") + 1] == "opus"
    assert argv[argv.index("--output-format") + 1] == "json"
    assert re.match(r"/hunt calc --max 2 --yes --budget 400000 --cost-log \S", argv[-1])
    name = Path(hunt["cwd"]).name
    assert re.fullmatch(r"calc-[0-9a-f]{6}", name)
    save = next(c for c in made if c["argv"][-1] == "Save all")
    assert save["argv"][save["argv"].index("--resume") + 1] == "sess-1"
    assert any("repro-verifier" in c["argv"][-1] for c in made)
    assert case["usd"] == 1.25 * len(made)
    assert case["tokens"] == 370 * len(made)

    assert not (home / ".bug-hunter" / "local" / name).exists()
    assert (home / ".bug-hunter" / "local" / "keep-me").is_dir()
    assert not Path(hunt["cwd"]).exists()


def test_run_marks_a_failed_case_and_goes_on(tmp_path):
    cases = tmp_path / "cases"
    for name in ("calc", "slow", "other"):
        repo, sha = make_upstream(tmp_path, name)
        planted = PLANTED_CORE
        make_case(cases, f"{name}-hunt", repo, sha, patch_of(repo, {f"{name}/core.py": planted}),
                  [{**P1, "file": f"{name}/core.py"}], name=name)
    env, home, log = fake_claude_env(tmp_path)
    env["FAKE_CLAUDE_FAIL"] = "calc-"
    env["FAKE_CLAUDE_SLEEP"] = "slow-"
    out = tmp_path / "out"

    run = bench("run", "calc-hunt", "slow-hunt", "other-hunt", "--cases", cases,
                "--labels", tmp_path / "labels", "--work", tmp_path / "work", "--out", out,
                "--model", "opus", "--yes", "--timeout", "2", env=env)
    assert run.returncode == 1
    assert "Traceback" not in run.stderr

    result = only_result(out)
    failed = result["cases"]["calc-hunt"]["runs"][0]
    slow = result["cases"]["slow-hunt"]["runs"][0]
    ok = result["cases"]["other-hunt"]["runs"][0]
    assert failed["status"] == "failed" and "boom" in failed["reason"]
    assert "\n" not in failed["reason"]
    assert slow["status"] == "failed" and "timed out" in slow["reason"]
    assert ok["status"] == "ok" and ok["found"] == ["P1"]
    assert result["total"]["planted"] == 1
    assert result["total"]["failed"] == ["calc-hunt#1", "slow-hunt#1"]


def test_committed_cases_pass_check_and_cover_the_suite():
    checked = bench("check")
    assert checked.returncode == 0, checked.stderr
    cases = [json.loads(p.read_text(encoding="utf-8"))
             for p in sorted((ROOT / "bench" / "cases").glob("*/case.json"))]
    hunt = [c for c in cases if c["tool"] == "hunt"]
    audit = [c for c in cases if c["tool"] == "audit"]
    for stack in ("python", "node", "go"):
        mine = [c for c in hunt if c["stack"] == stack]
        assert len(mine) == 2, stack
        assert all(sum(p["kind"] == "bug" for p in c["planted"]) >= 10 for c in mine), stack
        bad = sum(len(list((ROOT / "bench" / "cases" / c["id"] / "bad-drafts").glob("*.md")))
                  for c in mine)
        assert bad >= 5, stack
    assert len(audit) == 2
    assert all(sum(p["kind"] == "security" for p in c["planted"]) >= 5 for c in audit)
