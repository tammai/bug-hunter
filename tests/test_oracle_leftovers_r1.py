import json
import os
import subprocess

import pytest
from conftest import run_script
from test_oracle import DRAFT, SPEC, TEXTS, commit, hunted_repo, scope, story
from test_oracle_leftovers import history_calls, part


def windows_length(cmd):
    """The command line's length as CreateProcess counts it: quoted, escaped, in UTF-16 units."""
    return len(subprocess.list2cmdline(cmd).encode("utf-16-le")) // 2


def one_feature_repo(make_repo, names, lines="x = 1\n"):
    repo = make_repo({})
    lock = {"criteria": [{"id": "F-A-1.AC1", "feature": "F-A-1", "file": "features/a.md",
                          "level": 2, "text_sha256": None}]}
    commit(repo, {"spec/criteria.lock.json": json.dumps(lock),
                  "spec/features/a.md": story("F-A-1", [("F-A-1.AC1", "Given a, then b.")]),
                  **{n: lines for n in names},
                  ".sdlc/state/2026-01-01-m-a.md": (
                      "# a\n\n## Tasks\n1. **A** — AC-001\n   - Files: "
                      + ", ".join(f"`{n}`" for n in names) + "\n\n## Criteria\n- F-A-1.AC1\n")},
           "base")
    return repo


def test_history_batches_fit_the_windows_command_line(make_repo, monkeypatch):
    import oracle

    # Spaces are quoted and a character outside the BMP is two UTF-16 units on Windows.
    names = [f"src/a b/n 😀 {i:04}.py" for i in range(1000)]
    repo = one_feature_repo(make_repo, names)
    calls = history_calls(monkeypatch)
    out = oracle.build(str(repo), repo / "spec")
    assert len(calls) > 1
    assert all(windows_length(cmd) <= 30_000 for cmd in calls), [windows_length(c) for c in calls]
    named = [a for cmd in calls for a in cmd[cmd.index("--") + 1:]]
    assert sorted(named) == sorted(f":(literal){n}" for n in names)
    assert part(out, "F-A-1")["changed_lines"] == 8


@pytest.mark.parametrize("name", [
    "src/-x.py",
    pytest.param("src/*.py", marks=pytest.mark.skipif(
        os.name == "nt", reason="Windows forbids * in file names")),
    pytest.param("src/:(glob)**.py", marks=pytest.mark.skipif(
        os.name == "nt", reason="Windows forbids : in file names")),
])
def test_history_walk_passes_odd_names_literally(make_repo, monkeypatch, name):
    import oracle

    repo = one_feature_repo(make_repo, [name], "x = 1\ny = 2\n")
    commit(repo, {"src/other.py": "o = 1\n" * 40}, "other")
    calls = history_calls(monkeypatch)
    out = oracle.build(str(repo), repo / "spec")
    assert [cmd[cmd.index("--") + 1:] for cmd in calls] == [[f":(literal){name}"]]
    assert part(out, "F-A-1")["changed_lines"] == 2


def check(tmp_path, expected, *args):
    draft = tmp_path / "draft.md"
    draft.write_text(DRAFT.format(header="", expected=expected), encoding="utf-8")
    return run_script("drafts", "check", draft, *args)


def test_an_empty_or_unknown_feature_is_one_error_line(make_repo, tmp_path):
    repo = hunted_repo(make_repo)
    alone = check(tmp_path, "400, per F-TSK-01.AC2.", "--feature", "")
    assert alone.returncode == 1 and alone.stderr.strip() == "error: --feature needs --oracle"
    for feature in ("", "F-NOPE"):
        result = check(tmp_path, "Only a member (domain.md §Roles).", "--oracle",
                       repo / "spec", "--feature", feature)
        assert result.returncode == 1, feature
        assert result.stderr.strip() == "error: --feature names no feature of criteria.lock.json"
        assert "Traceback" not in result.stdout + result.stderr


def test_one_story_named_two_ways_is_read_once(make_repo):
    repo = hunted_repo(make_repo)
    lock = json.loads(SPEC["spec/criteria.lock.json"])
    for c in lock["criteria"]:
        if c["id"] == "F-TSK-01.AC2":
            c["file"] = "features/./F-TSK-01.md"
    commit(repo, {"spec/criteria.lock.json": json.dumps(lock)}, "two spellings")
    result, out = scope(repo)
    assert result.returncode == 0, result.stderr
    create = part(out, "F-TSK-01")
    assert create["stories"] == ["spec/features/F-TSK-01.md"]
    assert create["failure_modes"] == 2


def test_a_space_before_a_headings_colon_is_the_same_heading(make_repo):
    import drafts

    assert drafts.sections("## Expected :\nx\n")["expected"] == ["x"]
    repo = hunted_repo(make_repo)
    text = story("F-TSK-03", [("F-TSK-03.AC1", TEXTS["F-TSK-03.AC1"])], ["One", "Two"])
    commit(repo, {"spec/features/F-TSK-03.md": text.replace(
        "## Failure modes\n", "## Failure modes :\n")}, "spaced colon")
    _, out = scope(repo)
    assert part(out, "F-TSK-03")["failure_modes"] == 2
