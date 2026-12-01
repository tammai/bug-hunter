import json
import os
import shutil
import tempfile
from pathlib import Path

import pytest
from conftest import lock_dir, run_script, unlock_dir
from test_drafts import GOOD


def make_drafts(tmp_path, count=3):
    drafts = tmp_path / "drafts ü"
    drafts.mkdir()
    for n in range(1, count + 1):
        text = GOOD.replace("# Sort puts B10 before B2", f"# Bug {n}: $(touch pwned) `x`")
        (drafts / f"{n:02d}.md").write_text(text, encoding="utf-8")
    return drafts


def creates(calls):
    return [c for c in calls() if c[:2] == ["issue", "create"]]


def test_files_named_drafts_once(tmp_path, fake_gh):
    env, calls = fake_gh
    drafts = make_drafts(tmp_path)

    result = run_script("post", drafts, "1", "03", "--label", "bug", env=env, cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    assert creates(calls) == [
        ["issue", "create", "--title", f"Bug {n}: $(touch pwned) `x`",
         "--body-file", str(drafts / f"{n:02d}.md"), "--label", "bug"]
        for n in (1, 3)
    ]
    assert not (tmp_path / "pwned").exists()
    assert "https://github.com/o/r/issues/1" in result.stdout
    posted = json.loads((drafts / "posted.json").read_text(encoding="utf-8"))
    assert posted == {"01": "https://github.com/o/r/issues/1", "03": "https://github.com/o/r/issues/2"}

    result = run_script("post", drafts, "01", "2", "--label", "bug", env=env, cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    assert "01" in result.stdout and "already filed" in result.stdout
    assert [c[3] for c in creates(calls)] == [
        "Bug 1: $(touch pwned) `x`", "Bug 3: $(touch pwned) `x`", "Bug 2: $(touch pwned) `x`"
    ]
    posted = json.loads((drafts / "posted.json").read_text(encoding="utf-8"))
    assert sorted(posted) == ["01", "02", "03"]


def test_odd_bytes_from_gh_never_become_a_traceback(tmp_path, fake_gh):
    env, calls = fake_gh
    drafts = make_drafts(tmp_path, count=1)
    # Invalid UTF-8, and bytes cp1252 leaves undefined.
    env["FAKE_GH_STDERR_HEX"] = "ff81c5"
    result = run_script("post", drafts, "1", "--label", "bug", env=env)
    assert result.returncode == 0, result.stderr
    assert "Traceback" not in result.stderr
    assert "https://github.com/o/r/issues/1" in result.stdout

    env["FAKE_GH_FAIL_AT"] = "2"
    (drafts / "02.md").write_bytes((drafts / "01.md").read_bytes())
    failed = run_script("post", drafts, "2", "--label", "bug", env=env)
    assert failed.returncode == 1 and "Traceback" not in failed.stderr
    assert "could not create issue" in failed.stderr


def test_refuses_before_filing_and_keeps_partial_progress(tmp_path, fake_gh):
    env, calls = fake_gh
    drafts = make_drafts(tmp_path)

    missing = run_script("post", drafts, "1", "07", "--label", "bug", env=env)
    assert missing.returncode == 1 and "07" in missing.stderr
    assert creates(calls) == []

    (drafts / "02.md").write_text("# Bad draft\n\n## What happens\nx\n", encoding="utf-8")
    bad = run_script("post", drafts, "1", "2", "--label", "bug", env=env)
    assert bad.returncode == 1 and "02" in bad.stderr and "Expected" in bad.stderr
    assert creates(calls) == []

    not_a_number = run_script("post", drafts, "../01", "--label", "bug", env=env)
    assert not_a_number.returncode == 1 and creates(calls) == []

    env["FAKE_GH_AUTH_EXIT"] = "1"
    logged_out = run_script("post", drafts, "1", "--label", "bug", env=env)
    assert logged_out.returncode == 1 and "gh auth login" in logged_out.stderr
    assert creates(calls) == []
    del env["FAKE_GH_AUTH_EXIT"]

    (drafts / "posted.json").write_text("{broken", encoding="utf-8")
    corrupt = run_script("post", drafts, "1", "--label", "bug", env=env)
    assert corrupt.returncode == 1 and "posted.json" in corrupt.stderr
    assert creates(calls) == []
    (drafts / "posted.json").unlink()

    (drafts / "02.md").write_text(GOOD, encoding="utf-8")
    env["FAKE_GH_FAIL_AT"] = "2"
    partial = run_script("post", drafts, "1", "2", "3", "--label", "bug", env=env)
    assert partial.returncode == 1
    assert "02" in partial.stderr and "could not create issue" in partial.stderr
    assert len(creates(calls)) == 2
    posted = json.loads((drafts / "posted.json").read_text(encoding="utf-8"))
    assert posted == {"01": "https://github.com/o/r/issues/1"}

    no_gh = {**env, "PATH": str(tmp_path / "empty")}
    gone = run_script("post", drafts, "3", "--label", "bug", env=no_gh)
    assert gone.returncode == 1 and "Traceback" not in gone.stderr


def test_refuses_odd_numbers_duplicates_and_unusable_record(tmp_path, fake_gh):
    env, calls = fake_gh
    drafts = make_drafts(tmp_path)

    sup = run_script("post", drafts, "\u00b2", "--label", "bug", env=env)
    assert sup.returncode == 1 and "Traceback" not in sup.stderr

    (drafts / "3.md").write_text(GOOD, encoding="utf-8")
    dup = run_script("post", drafts, "3", "--label", "bug", env=env)
    assert dup.returncode == 1 and "03.md" in dup.stderr and "3.md" in dup.stderr
    (drafts / "3.md").unlink()

    (drafts / "posted.json").mkdir()
    as_dir = run_script("post", drafts, "1", "--label", "bug", env=env)
    assert as_dir.returncode == 1 and "posted.json" in as_dir.stderr
    assert "Traceback" not in as_dir.stderr
    (drafts / "posted.json").rmdir()

    lock_dir(drafts)
    try:
        locked = run_script("post", drafts, "1", "--label", "bug", env=env)
    finally:
        unlock_dir(drafts)
    assert locked.returncode == 1 and "writable" in locked.stderr
    assert creates(calls) == []


def test_a_refused_create_fails_at_once(tmp_path, monkeypatch):
    # Windows Python 3.12: a deny ACL refuses every create with PermissionError, and tempfile
    # retries that up to TMP_MAX (2**31) times. Played in-process on any OS.
    import post

    folder = tmp_path / "drafts"
    folder.mkdir()
    real_open, opens = os.open, []

    def refused(path, *args, **kwargs):
        if os.path.dirname(os.fspath(path)) != os.fspath(folder):
            return real_open(path, *args, **kwargs)
        opens.append(path)
        if len(opens) > 100:
            raise RuntimeError("still retrying a refused create")
        raise PermissionError(13, "Access is denied", os.fspath(path))

    monkeypatch.setattr(tempfile, "TMP_MAX", 2**31)
    monkeypatch.setattr(os, "open", refused)
    monkeypatch.setattr(os, "name", "nt")

    assert post._writable(folder) is False
    assert len(opens) == 1
    with pytest.raises(OSError):
        post._record(folder / "posted.json", {"01": "https://github.com/o/r/issues/1"})
    assert len(opens) == 2


def test_shows_url_when_recording_fails_after_filing(tmp_path, fake_gh):
    env, calls = fake_gh
    drafts = make_drafts(tmp_path)
    env["FAKE_GH_CHMOD_DIR"] = str(drafts)
    try:
        result = run_script("post", drafts, "1", "2", "--label", "bug", env=env)
    finally:
        unlock_dir(drafts)
    assert result.returncode == 1
    assert "https://github.com/o/r/issues/1" in result.stdout + result.stderr
    assert "not recorded" in result.stderr and "Traceback" not in result.stderr
    assert len(creates(calls)) == 1
    assert not [p for p in drafts.iterdir() if p.name.startswith(".posted-")]


@pytest.mark.skipif(os.name == "nt", reason="Windows keeps dropping the folder: symlinks there "
                    "need Developer Mode or admin")
def test_the_gh_guard_keeps_other_tools_in_gh_folders(tmp_path, monkeypatch):
    from conftest import gh_free_path
    folder = tmp_path / "brew bin"
    folder.mkdir()
    for name in ("gh", "uv"):
        (folder / name).write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        (folder / name).chmod(0o755)
    path = gh_free_path(str(folder), tmp_path / "shims")
    assert shutil.which("uv", path=path)
    assert not shutil.which("gh", path=path)
    # A relative PATH entry (node_modules/.bin) links to the same tools, not dangling names.
    monkeypatch.chdir(tmp_path)
    path = gh_free_path("brew bin", tmp_path / "shims2")
    assert shutil.which("uv", path=path) and not shutil.which("gh", path=path)


def test_tests_can_never_reach_a_logged_in_real_gh():
    # A placeholder, not an unset name: gh would otherwise use a login from the OS keyring.
    for name in ("GH_TOKEN", "GITHUB_TOKEN", "GH_ENTERPRISE_TOKEN", "GITHUB_ENTERPRISE_TOKEN"):
        assert os.environ[name] == "test-no-token", name
    config = Path(os.environ["GH_CONFIG_DIR"])
    assert config.is_dir() and not any(config.iterdir())
    for folder in os.environ["PATH"].split(os.pathsep):
        if folder and shutil.which("gh", path=folder):
            assert shutil.which("git", path=folder), f"a real gh is reachable in {folder}"
    if os.name != "nt":
        assert shutil.which("gh") is None
