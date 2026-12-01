import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time

import pytest
from test_bench import (
    BENCH,
    P1,
    PLANTED_CORE,
    bench,
    draft,
    make_case,
    make_upstream,
    only_result,
    patch_of,
    result_file,
    score,
    write_run,
)

FAKE = r'''#!{python}
import json, os, sys, time
from pathlib import Path

args = sys.argv[1:]
if args == ["--version"]:
    print("9.9.9 (Claude Code)")
    sys.exit(0)
cwd = Path.cwd()
prompt = args[-1]
with open(os.environ["FAKE_LOG"], "a", encoding="utf-8") as log:
    log.write(json.dumps({"argv": args, "cwd": str(cwd)}) + "\n")
if os.environ.get("FAKE_PID") and prompt.startswith(("/hunt", "/audit")):
    Path(os.environ["FAKE_PID"]).write_text(str(os.getpid()))
    time.sleep(60)
local = Path.home() / ".bug-hunter" / "local" / cwd.name
text = "done"
if prompt.startswith("/hunt") and not os.environ.get("FAKE_NO_HUNT"):
    cost_log = prompt.split("--cost-log ", 1)[1].strip().strip('"')
    with open(cost_log, "a", encoding="utf-8") as out:
        out.write(json.dumps({"stage": "hunt", "agent": "bug-hunter"}) + "\n")
    if os.environ.get("FAKE_DRAFT"):
        (local / "drafts").mkdir(parents=True, exist_ok=True)
        (local / "drafts" / "01.md").write_text(os.environ["FAKE_DRAFT"], encoding="utf-8")
if prompt.startswith("/hunt") and os.environ.get("FAKE_BREAK_LABELS"):
    Path(os.environ["FAKE_BREAK_LABELS"]).write_text("not json", encoding="utf-8")
if prompt == "yes, offline" and os.environ.get("FAKE_AUDIT_REPORT"):
    (local / "audit").mkdir(parents=True, exist_ok=True)
    (local / "audit" / "REPORT.md").write_text("# Report\n\nVerdict: Blocked\n", encoding="utf-8")
    (local / "audit" / "01.md").write_text("# Injection\n\nAt `calc/core.py:2`.\n",
                                           encoding="utf-8")
if "repro-verifier" in prompt:
    text = os.environ.get("FAKE_VERDICT", "VERDICT: DOES NOT REPRODUCE")
reply = {"type": "result", "is_error": False, "result": text, "total_cost_usd": 1.0,
         "usage": {"input_tokens": 1}}
if not os.environ.get("FAKE_NO_SESSION"):
    reply["session_id"] = "sess-1"
print(json.dumps(reply))
'''


@pytest.fixture
def fake(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    script = bin_dir / "claude"
    script.write_text(FAKE.replace("{python}", sys.executable), encoding="utf-8")
    script.chmod(0o755)
    home = tmp_path / "home"
    (home / ".bug-hunter" / "local" / "keep-me").mkdir(parents=True)
    log = tmp_path / "claude.log"
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
           "HOME": str(home), "FAKE_LOG": str(log)}
    return env, home, log


def run_bench(tmp_path, env, *cases, extra=()):
    return bench("run", *cases, "--cases", tmp_path / "cases", "--labels", tmp_path / "labels",
                 "--work", tmp_path / "work", "--out", tmp_path / "out", "--yes", *extra, env=env)


def prompts(log):
    return [json.loads(line)["argv"][-1] for line in log.read_text(encoding="utf-8").splitlines()]


MD = "\n".join(f"line {n}" for n in range(1, 20)) + "\n"


def test_qualified_function_names_match_both_ways(tmp_path):
    repo, sha = make_upstream(tmp_path)
    links = MD.replace("line 5\n", "line five\n")
    tables = links.replace("line 15\n", "line fifteen\n")
    cases = tmp_path / "cases"
    planted = [
        {"id": "A", "kind": "bug", "file": "calc/md.py", "function": "WikiLinks.sub",
         "lines": [5, 5], "summary": "a"},
        {"id": "B", "kind": "bug", "file": "calc/md.py", "function": "WikiTables.sub",
         "lines": [15, 15], "summary": "b"},
        {"id": "C", "kind": "bug", "file": "calc/core.py", "function": "Service.#update",
         "lines": [9, 9], "summary": "c"},
    ]
    make_case(cases, "c", repo, sha,
              patch_of(repo, {"calc/md.py": tables, "calc/core.py": PLANTED_CORE}), planted)
    run_dir = tmp_path / "run"
    write_run(run_dir, {"c": {"found": {
        "01.md": draft("Full", "`calc/md.py`, `WikiLinks.sub`, line 40: wrong."),
        "02.md": draft("Bare", "`calc/md.py`, `sub`, line 14: wrong."),
        "03.md": draft("Private", "`calc/core.py`, `#update`, line 60: wrong."),
        "04.md": draft("Ambiguous", "`calc/md.py`, `sub`: no lines given."),
    }}})

    matches = score(tmp_path, run_dir, cases)["cases"]["c"]["runs"][0]["matches"]
    assert matches == {"01.md": "A", "02.md": "B", "03.md": "C", "04.md": None}


def test_root_cause_spellings_are_read(tmp_path):
    repo, sha = make_upstream(tmp_path)
    cases = tmp_path / "cases"
    make_case(cases, "c", repo, sha, patch_of(repo, {"calc/core.py": PLANTED_CORE}), [P1])
    run_dir = tmp_path / "run"
    write_run(run_dir, {"c": {"found": {
        "01.md": draft("Colon", "`calc/core.py:9`: returns high - 1."),
        "02.md": draft("Range", "`calc/core.py:8-9` in `clamp()`."),
        "03.md": draft("Receiver", "`calc/core.py`, `(*Box).clamp`, line 50."),
        "04.md": draft("Anchor", "`calc/core.py#L9`: the comparison."),
        "05.md": draft("Second", "`calc/main.py` calls `calc/core.py`, line 9: off by one."),
    }}})

    matches = score(tmp_path, run_dir, cases)["cases"]["c"]["runs"][0]["matches"]
    assert matches == {f"0{n}.md": "P1" for n in range(1, 6)}


def test_malformed_data_gives_one_error_line(tmp_path):
    repo, sha = make_upstream(tmp_path)
    cases = tmp_path / "cases"
    patch = patch_of(repo, {"calc/core.py": PLANTED_CORE})
    make_case(cases, "good", repo, sha, patch, [P1])
    bad = make_case(cases, "bad", repo, sha, patch, [{**P1, "file": ["calc/core.py"]}])
    data = json.loads((bad / "case.json").read_text(encoding="utf-8"))
    data.update({"tool": ["hunt"], "repo": 7, "stack": ["python"]})
    (bad / "case.json").write_text(json.dumps(data), encoding="utf-8")

    checked = bench("check", "--cases", cases)
    assert checked.returncode == 1 and "Traceback" not in checked.stderr
    assert all(line.startswith("error: ") for line in checked.stderr.splitlines())
    assert {"tool", "repo", "stack", "file"} <= {
        word for line in checked.stderr.splitlines() for word in re.findall(r"\w+", line)}

    (bad / "case.json").unlink()
    (bad / "plant.patch").unlink()
    bad.rmdir()
    run_dir = tmp_path / "run"
    labels = tmp_path / "labels"
    labels.mkdir()
    shapes = [
        ([{"run": 1, "status": "ok"}], None),
        ([{"case": "../good", "run": 1, "status": "ok"}], None),
        ([{"case": "good", "run": 1, "status": "ok", "usd": "a lot"}], None),
        ([{"case": "good", "run": 1, "status": "ok"}],
         {"entries": [{"file": "x", "function": ["f"], "verdict": "real"}]}),
    ]
    for entries, label in shapes:
        run_dir.mkdir(exist_ok=True)
        (run_dir / "run.json").write_text(json.dumps({"meta": {}, "cases": entries}),
                                          encoding="utf-8")
        if label:
            (labels / "good.json").write_text(json.dumps(label), encoding="utf-8")
        scored = bench("score", run_dir, "--cases", cases, "--labels", labels)
        assert scored.returncode == 1, entries
        assert "Traceback" not in scored.stderr
        assert len(scored.stderr.strip().splitlines()) == 1 and scored.stderr.startswith("error:")

    broken = tmp_path / "broken.json"
    broken.write_text(json.dumps({"meta": {}, "cases": {"x": ["not", "a", "slot"]}}),
                      encoding="utf-8")
    reported = bench("report", broken)
    assert reported.returncode == 1 and "Traceback" not in reported.stderr


def test_check_fails_closed_on_comment_markers(tmp_path):
    repo, sha = make_upstream(tmp_path)
    cases = tmp_path / "cases"
    ok_html = "<p>{{ body|safe }}</p>\n"
    make_case(cases, "html-ok", repo, sha, patch_of(repo, {"calc/page.html": ok_html}),
              [{**P1, "file": "calc/page.html", "lines": [1, 1]}])
    hints = {
        "html-comment": ("calc/page.html", "<p>x</p> <!-- off by one -->\n"),
        "jinja-comment": ("calc/page.html", "{# wrong #}<p>x</p>\n"),
        "docstring": ("calc/core.py", PLANTED_CORE.replace(
            "    return x\n", '    """Off by one on purpose."""\n    return x\n')),
        "unknown-type": ("calc/notes.txt", "a\n"),
    }
    for case_id, (path, text) in hints.items():
        lines = [9, 9] if path == "calc/core.py" else [1, 1]
        make_case(cases, case_id, repo, sha, patch_of(repo, {path: text}),
                  [{**P1, "file": path, "lines": lines}])

    checked = bench("check", "--cases", cases)
    assert checked.returncode == 1
    for case_id in hints:
        assert f" {case_id}:" in checked.stderr, case_id
    assert " html-ok:" not in checked.stderr


def test_check_refuses_option_like_repo_and_paths(tmp_path):
    repo, sha = make_upstream(tmp_path)
    cases = tmp_path / "cases"
    patch = patch_of(repo, {"calc/core.py": PLANTED_CORE})
    for case_id, change in {"dash-repo": {"repo": "--upload-pack=touch x"},
                            "relative-repo": {"repo": "upstream/calc"},
                            "spaced-path": {"paths": ["calc --max 50"]},
                            "dash-path": {"paths": ["-x"]}}.items():
        folder = make_case(cases, case_id, repo, sha, patch, [P1])
        data = json.loads((folder / "case.json").read_text(encoding="utf-8"))
        data.update(change)
        (folder / "case.json").write_text(json.dumps(data), encoding="utf-8")

    checked = bench("check", "--cases", cases)
    assert checked.returncode == 1
    for case_id in ("dash-repo", "relative-repo", "spaced-path", "dash-path"):
        assert f" {case_id}:" in checked.stderr, case_id


def test_a_run_without_a_session_or_report_fails(tmp_path, fake):
    env, _home, _log = fake
    repo, sha = make_upstream(tmp_path)
    patch = patch_of(repo, {"calc/core.py": PLANTED_CORE.replace("a + b", "a + b + 0")})
    sec = {"id": "S1", "kind": "security", "file": "calc/core.py", "function": "add",
           "lines": [2, 2], "summary": "s"}
    make_case(tmp_path / "cases", "calc-hunt", repo, sha, patch, [P1])
    make_case(tmp_path / "cases", "calc-audit", repo, sha, patch, [sec], tool="audit")

    no_session = run_bench(tmp_path, {**env, "FAKE_NO_SESSION": "1"}, "calc-hunt")
    assert no_session.returncode == 1
    row = only_result(tmp_path / "out")["cases"]["calc-hunt"]["runs"][0]
    assert row["status"] == "failed" and "session" in row["reason"]

    for folder in (tmp_path / "out").iterdir():
        shutil.rmtree(folder)
    no_report = run_bench(tmp_path, env, "calc-audit")
    assert no_report.returncode == 1
    row = only_result(tmp_path / "out")["cases"]["calc-audit"]["runs"][0]
    assert row["status"] == "failed" and "REPORT.md" in row["reason"]

    for folder in (tmp_path / "out").iterdir():
        shutil.rmtree(folder)
    audited = run_bench(tmp_path, {**env, "FAKE_AUDIT_REPORT": "1"}, "calc-audit")
    assert audited.returncode == 0, audited.stderr
    row = only_result(tmp_path / "out")["cases"]["calc-audit"]["runs"][0]
    assert row["status"] == "ok" and row["found"] == ["S1"]


def test_verifier_gets_installs_a_whole_draft_and_a_lenient_verdict(tmp_path, fake):
    env, _home, log = fake
    repo, sha = make_upstream(tmp_path)
    (repo / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n", encoding="utf-8")
    (repo / "package.json").write_text('{"name": "calc"}\n', encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@e", "commit", "-qm", "lock"],
                   cwd=repo, check=True)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True,
                         text=True, check=True).stdout.strip()
    bad = draft("Not a bug", "`calc/core.py`, `add`, line 2: no.")
    make_case(tmp_path / "cases", "calc-hunt", repo, sha,
              patch_of(repo, {"calc/core.py": PLANTED_CORE}), [P1],
              bad={"bad-01.md": bad, "bad-02.md": bad})

    run = run_bench(tmp_path, {**env, "FAKE_VERDICT": "Done.\n**VERDICT: REPRODUCES.**"},
                    "calc-hunt")
    assert run.returncode == 0, run.stderr
    verify = [p for p in prompts(log) if "repro-verifier" in p]
    assert len(verify) == 2
    assert all("pnpm install --frozen-lockfile --ignore-scripts" in p for p in verify)
    for prompt in verify:
        fence = re.search(r"^(`{4,})", prompt, re.M)
        assert fence, prompt
        body = prompt.split(fence[1], 2)[1]
        assert bad.strip() in body
    row = only_result(tmp_path / "out")["cases"]["calc-hunt"]["runs"][0]
    assert (row["bad_drafts"], row["false_passes"]) == (2, 2)


def test_report_totals_leave_out_failed_cases(tmp_path):
    before = result_file(tmp_path / "a.json", "opus", {"x": [3, 3], "y": [2, 2]})
    after = result_file(tmp_path / "b.json", "opus", {"x": [4, 4], "y": [2, 2]})
    data = json.loads(after.read_text(encoding="utf-8"))
    for run in data["cases"]["y"]["runs"]:
        run.update({"status": "failed", "reason": "boom"})
        del run["found"]
    after.write_text(json.dumps(data), encoding="utf-8")

    report = bench("report", before, after)
    assert report.returncode == 0, report.stderr
    total = next(line for line in report.stdout.splitlines()
                 if line.lstrip("| ").lower().startswith("total"))
    assert "| 3 | 4 | +1 |" in total
    assert "y" in report.stdout.split("| total")[1]


def test_quick_prefers_the_case_with_bad_drafts(tmp_path, fake):
    env, _home, log = fake
    cases = tmp_path / "cases"
    for name, bad in (("acast", None), ("bgodot", {"bad-01.md": draft("x", "`a.go`, `f`.")})):
        repo, sha = make_upstream(tmp_path, name)
        case = make_case(cases, f"go-{name}", repo, sha,
                         patch_of(repo, {f"{name}/core.py": PLANTED_CORE}),
                         [{**P1, "file": f"{name}/core.py"}], name=name, bad=bad)
        data = json.loads((case / "case.json").read_text(encoding="utf-8"))
        data["stack"] = "go"
        (case / "case.json").write_text(json.dumps(data), encoding="utf-8")

    run = run_bench(tmp_path, env, extra=("--quick",))
    assert run.returncode == 0, run.stderr
    cwds = {json.loads(line)["cwd"].rsplit("/", 1)[-1].rsplit("-", 1)[0]
            for line in log.read_text(encoding="utf-8").splitlines()}
    assert cwds == {"bgodot"}


@pytest.mark.skipif(os.name == "nt", reason="sends SIGINT to the run, a POSIX signal")
def test_interrupting_a_run_stops_claude(tmp_path, fake):
    env, home, _log = fake
    repo, sha = make_upstream(tmp_path)
    make_case(tmp_path / "cases", "calc-hunt", repo, sha,
              patch_of(repo, {"calc/core.py": PLANTED_CORE}), [P1])
    pid_file = tmp_path / "claude.pid"
    proc = subprocess.Popen(
        [sys.executable, str(BENCH), "run", "calc-hunt", "--cases", str(tmp_path / "cases"),
         "--labels", str(tmp_path / "labels"), "--work", str(tmp_path / "work"),
         "--out", str(tmp_path / "out"), "--yes"],
        env={**env, "FAKE_PID": str(pid_file)}, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True)
    deadline = time.monotonic() + 20
    while not pid_file.exists() and time.monotonic() < deadline:
        time.sleep(0.05)
    assert pid_file.exists(), proc.communicate(timeout=5)
    claude_pid = int(pid_file.read_text())
    proc.send_signal(signal.SIGINT)
    _out, err = proc.communicate(timeout=20)

    assert proc.returncode == 130 and "Traceback" not in err
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        try:
            os.kill(claude_pid, 0)
        except ProcessLookupError:
            break
        time.sleep(0.05)
    else:
        pytest.fail("claude still running after the run was interrupted")
    assert sorted(p.name for p in (home / ".bug-hunter" / "local").iterdir()) == ["keep-me"]
    assert not list((tmp_path / "out").glob("[!.]*"))


def commit_files(repo, files):
    for path, text in files.items():
        (repo / path).parent.mkdir(parents=True, exist_ok=True)
        (repo / path).write_text(text, encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@e", "commit", "-qm", "more"],
                   cwd=repo, check=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True,
                          check=True).stdout.strip()


JS = "/*\n * Helpers.\n */\nfunction f(a) {\n  return a;\n}\n"
PY = 'def g(a):\n    """Return a.\n\n    Plainly.\n    """\n    return a\n'


def test_check_refuses_lines_added_inside_comments(tmp_path):
    repo, _ = make_upstream(tmp_path)
    sha = commit_files(repo, {"calc/util.js": JS, "calc/g.py": PY})
    cases = tmp_path / "cases"
    hints = {
        "star": ("calc/util.js", JS.replace(" * Helpers.\n", " * Helpers.\n * off by one\n"), 3),
        "in-block": ("calc/util.js", JS.replace(" * Helpers.\n", " * Helpers.\n   off by one\n"),
                     3),
        "in-docstring": ("calc/g.py",
                         PY.replace("    Plainly.\n", "    Plainly.\n    off by one\n"), 5),
        "raw-docstring": ("calc/g.py", PY.replace("    return a\n", '    r"""x"""\n    return a\n'),
                          6),
    }
    for case_id, (path, text, line) in hints.items():
        make_case(cases, case_id, repo, sha, patch_of(repo, {path: text}),
                  [{**P1, "file": path, "lines": [line, line]}])
    code = JS.replace("return a;", "return a + 1;")
    make_case(cases, "code-ok", repo, sha, patch_of(repo, {"calc/util.js": code}),
              [{**P1, "file": "calc/util.js", "lines": [5, 5]}])

    checked = bench("check", "--cases", cases)
    assert checked.returncode == 1
    for case_id in hints:
        assert f" {case_id}:" in checked.stderr, (case_id, checked.stderr)
    assert " code-ok:" not in checked.stderr


GLOB_JS = 'const files = "src/**/*.js";\nfunction f(a) {\n  return a;\n}\n'
DOC_PY = ('def g(a):\n    """Return a.\n\n    Plainly.\n    """\n    b = a\n    c = b\n    d = c\n'
          '    return d\n\n\nQUERY = """\nSELECT *\nFROM t\n"""\n')


def test_check_accepts_code_near_strings_and_docstrings(tmp_path):
    repo, _ = make_upstream(tmp_path)
    sha = commit_files(repo, {"calc/glob.js": GLOB_JS, "calc/doc.py": DOC_PY})
    cases = tmp_path / "cases"
    plants = {
        "glob-string": ("calc/glob.js",
                        GLOB_JS.replace("  return a;\n", "  const b = a;\n  return b + 1;\n"),
                        3),
        "after-docstring": ("calc/doc.py", DOC_PY.replace("    d = c\n", "    d = c + 1\n"), 8),
        "in-sql-string": ("calc/doc.py", DOC_PY.replace("FROM t\n", "FROM t WHERE 1\n"), 14),
    }
    for case_id, (path, text, line) in plants.items():
        make_case(cases, case_id, repo, sha, patch_of(repo, {path: text}),
                  [{**P1, "file": path, "lines": [line, line]}])

    checked = bench("check", "--cases", cases)
    assert checked.returncode == 0, checked.stderr


def test_report_total_says_when_no_case_compares(tmp_path):
    before = result_file(tmp_path / "a.json", "opus", {"x": [3]})
    after = result_file(tmp_path / "b.json", "opus", {"x": [3]})
    data = json.loads(after.read_text(encoding="utf-8"))
    data["cases"]["x"]["runs"][0].update({"status": "failed", "reason": "boom"})
    after.write_text(json.dumps(data), encoding="utf-8")

    report = bench("report", before, after)
    total = next(line for line in report.stdout.splitlines()
                 if line.lstrip("| ").lower().startswith("total"))
    assert "within noise" not in total and "no case" in total


def hunt_case(tmp_path, paths=None):
    repo, sha = make_upstream(tmp_path)
    case = make_case(tmp_path / "cases", "calc-hunt", repo, sha,
                     patch_of(repo, {"calc/core.py": PLANTED_CORE}), [P1],
                     bad={"bad-01.md": draft("No", "`calc/core.py`, `add`, line 2: no.")})
    if paths:
        data = json.loads((case / "case.json").read_text(encoding="utf-8"))
        data["paths"] = paths
        (case / "case.json").write_text(json.dumps(data), encoding="utf-8")
    return case


def test_a_run_is_never_lost_or_overwritten(tmp_path, fake):
    env, _home, log = fake
    hunt_case(tmp_path)
    labels = tmp_path / "labels"
    labels.mkdir()
    (labels / "calc-hunt.json").write_text("not json", encoding="utf-8")

    refused = run_bench(tmp_path, env, "calc-hunt")
    assert refused.returncode == 1 and "calc-hunt.json" in refused.stderr
    assert not log.exists() or not prompts(log)

    (labels / "calc-hunt.json").write_text(json.dumps({"entries": []}), encoding="utf-8")
    broken = run_bench(tmp_path, {**env, "FAKE_BREAK_LABELS": str(labels / "calc-hunt.json")},
                       "calc-hunt")
    assert broken.returncode == 1 and "Traceback" not in broken.stderr
    kept = [p for p in (tmp_path / "out").iterdir() if not p.name.startswith(".")]
    assert len(kept) == 1 and (kept[0] / "run.json").is_file()
    assert "bench.py score" in broken.stderr and str(kept[0]) in broken.stderr

    (labels / "calc-hunt.json").write_text(json.dumps({"entries": []}), encoding="utf-8")
    again = run_bench(tmp_path, env, "calc-hunt")
    assert again.returncode == 0, again.stderr
    folders = sorted(p for p in (tmp_path / "out").iterdir() if not p.name.startswith("."))
    assert len(folders) == 2 and (kept[0] / "run.json").is_file()


def test_a_hunt_that_never_ran_fails_but_an_empty_one_scores_zero(tmp_path, fake):
    env, _home, _log = fake
    hunt_case(tmp_path)

    never = run_bench(tmp_path, {**env, "FAKE_NO_HUNT": "1"}, "calc-hunt")
    assert never.returncode == 1
    out = tmp_path / "out"
    row = only_result(out)["cases"]["calc-hunt"]["runs"][0]
    assert row["status"] == "failed" and "didn't run" in row["reason"]

    shutil.rmtree(out)
    empty = run_bench(tmp_path, env, "calc-hunt")
    assert empty.returncode == 0, empty.stderr
    row = only_result(out)["cases"]["calc-hunt"]["runs"][0]
    assert row["status"] == "ok" and row["found"] == []


def test_installs_are_found_before_any_spending(tmp_path, fake):
    env, _home, log = fake
    hunt_case(tmp_path, paths=["nowhere"])

    run = run_bench(tmp_path, env, "calc-hunt")
    assert run.returncode == 1
    row = only_result(tmp_path / "out")["cases"]["calc-hunt"]["runs"][0]
    assert row["status"] == "failed" and "scope.py" in row["reason"]
    assert not log.exists() or not prompts(log)


def test_report_totals_use_each_cases_mean(tmp_path):
    before = result_file(tmp_path / "a.json", "opus", {"x": [3, 3], "y": [2, 2]})
    after = result_file(tmp_path / "b.json", "opus", {"x": [4, 4], "y": [2, 2]})
    data = json.loads(before.read_text(encoding="utf-8"))
    data["cases"]["y"]["runs"][1].update({"status": "failed", "reason": "boom"})
    before.write_text(json.dumps(data), encoding="utf-8")

    report = bench("report", before, after)
    assert report.returncode == 0, report.stderr
    total = next(line for line in report.stdout.splitlines()
                 if line.lstrip("| ").lower().startswith("total"))
    assert "| 5 | 6 | +1 |" in total


def test_score_refuses_a_case_whose_id_isnt_its_folder(tmp_path):
    repo, sha = make_upstream(tmp_path)
    cases = tmp_path / "cases"
    folder = make_case(cases, "good", repo, sha, patch_of(repo, {"calc/core.py": PLANTED_CORE}),
                       [P1])
    data = json.loads((folder / "case.json").read_text(encoding="utf-8"))
    data["id"] = "../elsewhere"
    (folder / "case.json").write_text(json.dumps(data), encoding="utf-8")
    run_dir = tmp_path / "run"
    write_run(run_dir, {"good": {}})

    scored = bench("score", run_dir, "--cases", cases, "--labels", tmp_path / "labels")
    assert scored.returncode == 1 and scored.stderr.startswith("error:")
    assert len(scored.stderr.strip().splitlines()) == 1

