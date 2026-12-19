import json
import os
import subprocess
import sys

import drafts
import finding_v1
import live_proxy
from conftest import SCRIPTS
from live_proxy import _leaves_base
from test_q3_replay_leftovers import answers, rendered_draft, two_targets
from test_reference import CREATE_AND_READ, FAIL, PASS, http_draft


def test_any_non_name_character_ends_a_dot_segment():
    # Windows best-fit reads the Yen and Won signs (and their fullwidth forms) as `\`.
    for path in ("/..%c2%a5x", "/..%e2%82%a9x", "/..%ef%bf%a5x", "/..%ef%bf%a6x", "/..%u00a5x",
                 "/a%c2%a5..%c2%a5..%c2%a5x", "/..%c2%a7x", "/..!x", "/..@x"):
        assert _leaves_base(path), path
    for path in ("/..a/x", "/a..b/c", "/v1.2/x", "/x/..-y/z", "/x/.._y", "/x/..~y", "/b..",
                 "/a%c2%a5b", "/x/.;v=1", "/caf%C3%A9", "/caf%e9", "/%E6%97%A5%E6%9C%AC"):
        assert not _leaves_base(path), path


def test_low_byte_and_latin1_spellings_are_checked():
    # A decoder that keeps a code point's low byte reads `%u012e` as `.`; one that reads
    # Latin-1 and normalizes reads `%²e` as `%2e`.
    for path in ("/%u012e%u012e/x", "/%u022e%u022e/x", "/a/%u012f..%u012fx",
                 "/%25%b2e%25%b2e/x"):
        assert _leaves_base(path), path
    for path in ("/%u0141", "/d/%25u0041", "/caf%e9", "/%b2", "/a%bcb"):
        assert not _leaves_base(path), path


def test_too_many_spellings_has_its_own_reason(monkeypatch):
    # Independent encodings (a %25 chain beside a %u chain) multiply the spellings.
    branching = "/a%252541b%u0025u0041c"
    assert _leaves_base(branching) is None
    deep = "/a" + "%" + "25" * 11 + "41"
    assert "10 rounds" in _leaves_base(deep)
    assert "spellings" not in _leaves_base(deep)
    monkeypatch.setattr(live_proxy, "MAX_PATH_SPELLINGS", 3)
    reason = _leaves_base(branching)
    assert reason and "spellings" in reason, reason


def test_a_refusal_names_the_same_reason_in_every_process():
    # Two reasons hold at once: a dot segment and a NUL.
    code = ("import sys; sys.path.insert(0, sys.argv[1]); import live_proxy; "
            "print(live_proxy._leaves_base('/%2e%2e/%u0000'))")
    seen = set()
    for seed in ("1", "2", "3", "4", "5", "6"):
        out = subprocess.run([sys.executable, "-c", code, str(SCRIPTS)], capture_output=True,
                             text=True, env=dict(os.environ, PYTHONHASHSEED=seed), check=True)
        seen.add(out.stdout)
    assert len(seen) == 1, seen


def test_check_keeps_each_targets_problems_together(make_repo, tmp_path, monkeypatch, capsys):
    repo = two_targets(make_repo, tmp_path, monkeypatch)
    text = http_draft(CREATE_AND_READ).replace(
        "Set before running: `BASE`, `REF_BASE`, `ACCEPT_ACCOUNT_BOB`\n", "").replace(
        "It crashes.", "It crashes on ref.example.test.")
    draft = rendered_draft(tmp_path, text)
    code = drafts._main(["check", str(draft), "--repo", str(repo), "--target", "uat",
                         "--reference", "ref"])
    assert code == 1
    assert capsys.readouterr().out.splitlines() == [
        "missing a 'Set before running:' line naming BASE",
        'names the reference\'s host: write "$REF_BASE" instead',
        "missing a 'Set before running:' line naming REF_BASE",
    ]


def test_write_checks_each_target_in_turn(make_repo, tmp_path, monkeypatch, capsys):
    # The rebuild's checks (its echo, then the draft) come before the reference's.
    repo = two_targets(make_repo, tmp_path, monkeypatch)
    draft = tmp_path / "d.md"
    draft.write_text(http_draft(CREATE_AND_READ).replace(
        "It crashes.", "It crashes on uat.example.test."), encoding="utf-8")
    rebuild, reference = tmp_path / "r1.json", tmp_path / "r2.json"
    rebuild.write_text(json.dumps({**FAIL, "message": 'step 1 /next: got "https://ref.example'
                                   '.test/x"'}), encoding="utf-8")
    reference.write_text(json.dumps(PASS), encoding="utf-8")
    code = finding_v1._main(["write", "--repo", str(repo), "--out", str(tmp_path / "out"),
                             "--draft", str(draft), "--rebuild", str(rebuild), "--reference",
                             str(reference), "--target", "uat", "--ref-target", "ref"])
    assert code == 1
    err = capsys.readouterr().err
    assert err.startswith("error: the finding's draft names the target's host"), err


def test_a_path_urlsplit_cant_parse_is_answered(make_repo, tmp_path):
    paths = ["//[/../x", "//[x", "//]/a?_method=DELETE"]
    got, reached, logged = answers(make_repo, tmp_path, paths)
    status, body = got["//[/../x"]
    assert status == 400 and "dots" in json.loads(body)["error"], (status, body)
    assert got["//]/a?_method=DELETE"][0] == 403, got
    assert any("dots" in e.get("note", "") for e in logged), logged
    # http.server collapses a leading `//` before the proxy sees it, so urlsplit never meets
    # the `[` as a host.
    assert [e["path"] for e in logged if e["status"] == 403] == ["/]/a"], logged
    assert len(reached) == 1, reached
