import json

import finding_v1
from live_proxy import _leaves_base
from test_live_proxy import entries, stop
from test_q3_replay_leftovers import counting_spellings, get, proxy_on
from test_reference import CREATE_AND_READ, FAIL, PASS, http_draft


def test_a_dot_run_touched_by_a_name_passes_whole():
    # The run is judged as one unit: a name at either end of it, however long, keeps it a name.
    for path in ("/posts/wait...", "/posts/wait%E2%80%A6", "/a/...b", "/a/b....c", "/x.../y",
                 "/files/Chapter%201...%20The%20End", "/.. a/x", "/[...slug]",
                 "/compare/v1.0...", "/f/%E6%97%A5%E6%9C%AC../x", "/caf%C3%A9../x"):
        assert not _leaves_base(path), path
    for path in ("/.../x", "/.. /x", "/..%20/x", "/..;/x", "/a/%252e%252e%252e/x", "/..",
                 "/a/ ../x", "/..%c2%a5x", "/a%c2%a5..%c2%a5..%c2%a5x", "/%25%b2e%25%b2e/x",
                 "/..%e2%88%95x"):
        assert _leaves_base(path), path


def test_an_absolute_form_path_urlsplit_cant_parse_is_answered(make_repo, tmp_path):
    proxy, stub, base, stub_log, log = proxy_on(make_repo, tmp_path)
    try:
        status, body = get(base, base + "//[/../x")
        forwarded = get(base, base + "//[x?q=1")
    finally:
        stop(proxy, stub)
    assert status == 400 and "dots" in json.loads(body)["error"], (status, body)
    assert forwarded[0] == 404, forwarded
    assert [e["path"] for e in entries(stub_log)] == ["/api/[x"]
    assert any("dots" in e.get("note", "") for e in entries(log))


def test_write_without_targets_decodes_nothing(make_repo, tmp_path, monkeypatch):
    repo = make_repo({"a.py": ""})
    draft = tmp_path / "d.md"
    draft.write_text(http_draft(CREATE_AND_READ), encoding="utf-8")
    rebuild, reference = tmp_path / "r1.json", tmp_path / "r2.json"
    rebuild.write_text(json.dumps(FAIL), encoding="utf-8")
    reference.write_text(json.dumps(PASS), encoding="utf-8")
    texts = counting_spellings(monkeypatch)
    code = finding_v1._main(["write", "--repo", str(repo), "--out", str(tmp_path / "out"),
                             "--draft", str(draft), "--rebuild", str(rebuild), "--reference",
                             str(reference)])
    assert code == 0
    assert texts == []
