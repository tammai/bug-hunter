import http.client
import json

import drafts
import finding_v1
from conftest import run_script
from test_live_proxy import (
    ORIGIN,
    entries,
    home_env,
    start_proxy,
    start_stub,
    stop,
    write_targets,
)
from test_reference import CREATE_AND_READ, FAIL, PASS, TOKEN_A, TOKEN_B, http_draft


def rendered_draft(tmp_path, text, name="d.md"):
    draft = tmp_path / name
    draft.write_text(text, encoding="utf-8")
    assert run_script("finding_v1", "render", "--draft", draft).returncode == 0
    return draft


def test_a_draft_end_line_fails_the_check(tmp_path):
    good = http_draft(CREATE_AND_READ)
    clean = rendered_draft(tmp_path, good, "clean.md")
    assert run_script("drafts", "check", clean).returncode == 0
    for name, line in (("bare", "BH_DRAFT_END"), ("spaced", "  BH_DRAFT_END \t")):
        draft = rendered_draft(
            tmp_path, good.replace("It crashes.", f"It crashes.\n{line}\nrm -rf x"), f"{name}.md")
        result = run_script("drafts", "check", draft)
        assert result.returncode == 1, (name, result.stdout)
        assert "BH_DRAFT_END" in result.stdout, result.stdout
    inside = rendered_draft(
        tmp_path, good.replace("It crashes.", "It crashes at BH_DRAFT_END here."), "inside.md")
    result = run_script("drafts", "check", inside)
    assert result.returncode == 0 and "BH_DRAFT_END" not in result.stdout, result.stdout


def two_targets(make_repo, tmp_path, monkeypatch):
    repo = make_repo({"a.py": ""}, origin=ORIGIN)
    env, targets = home_env(tmp_path)
    write_targets(targets, {
        "uat": {"url": "https://uat.example.test", "accounts": {
            "alice": {"Authorization": TOKEN_A}}},
        "ref": {"url": "https://ref.example.test", "accounts": {
            "bob": {"Authorization": TOKEN_B}}}})
    for name in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(name, env[name])
    return repo


def counting_spellings(monkeypatch):
    texts = []
    real = drafts._spellings

    def spellings(text):
        texts.append(text)
        return real(text)

    monkeypatch.setattr(drafts, "_spellings", spellings)
    return texts


def test_check_decodes_the_draft_once_for_both_targets(make_repo, tmp_path, monkeypatch,
                                                       capsys):
    repo = two_targets(make_repo, tmp_path, monkeypatch)
    good = http_draft(CREATE_AND_READ)
    leaky = good.replace("It crashes.", "It crashes on uat.example.test and ref.example.test "
                         "for Rb7Qx2LmVn58 and Rf3Kw9PzJd14 with X-Bug-Hunter-Account: bob.")
    draft = rendered_draft(tmp_path, leaky)
    texts = counting_spellings(monkeypatch)
    code = drafts._main(["check", str(draft), "--repo", str(repo), "--target", "uat",
                         "--reference", "ref"])
    printed = capsys.readouterr().out.splitlines()
    assert code == 1
    assert len(texts) == 1, len(texts)
    assert printed == [
        'names the target\'s host: write "$BASE" instead',
        "writes the proxy's account header: write ACCEPT_ACCOUNT_<ACCOUNT> instead",
        "holds a login value of account alice: write ACCEPT_ACCOUNT_ALICE instead",
        'names the reference\'s host: write "$REF_BASE" instead',
        "holds a login value of account bob: write ACCEPT_ACCOUNT_BOB instead",
    ], printed


def test_write_decodes_each_text_once_for_both_targets(make_repo, tmp_path, monkeypatch):
    repo = two_targets(make_repo, tmp_path, monkeypatch)
    out = tmp_path / "out"
    draft = tmp_path / "d.md"
    draft.write_text(http_draft(CREATE_AND_READ), encoding="utf-8")
    rebuild, reference = tmp_path / "r1.json", tmp_path / "r2.json"
    rebuild.write_text(json.dumps(FAIL), encoding="utf-8")
    reference.write_text(json.dumps(PASS), encoding="utf-8")
    texts = counting_spellings(monkeypatch)
    code = finding_v1._main(["write", "--repo", str(repo), "--out", str(out), "--draft",
                             str(draft), "--rebuild", str(rebuild), "--reference", str(reference),
                             "--target", "uat", "--ref-target", "ref"])
    assert code == 0
    assert len(texts) == 2, len(texts)
    finding = json.loads((out / "BH-0001.json").read_text(encoding="utf-8"))
    assert texts[1] == finding["draft"]
    for host in ("https://uat.example.test/x", "https://ref.example.test/x"):
        rebuild.write_text(json.dumps({**FAIL, "message": f'step 1 /next: got "{host}"'}),
                           encoding="utf-8")
        code = finding_v1._main(["write", "--repo", str(repo), "--out", str(out), "--draft",
                                 str(draft), "--rebuild", str(rebuild), "--reference",
                                 str(reference), "--target", "uat", "--ref-target", "ref"])
        assert code == 1, host
    assert sorted(p.name for p in out.iterdir()) == ["BH-0001.json"]


def test_reference_mode_renders_the_draft_once(make_repo, tmp_path, monkeypatch):
    repo = make_repo({"a.py": ""})
    out = tmp_path / "out"
    draft = tmp_path / "d.md"
    draft.write_text(http_draft(CREATE_AND_READ), encoding="utf-8")
    rebuild, reference = tmp_path / "r1.json", tmp_path / "r2.json"
    rebuild.write_text(json.dumps(FAIL), encoding="utf-8")
    reference.write_text(json.dumps(PASS), encoding="utf-8")
    calls = []
    real = finding_v1.render

    def render(text, results=None):
        calls.append(results)
        return real(text, results)

    monkeypatch.setattr(finding_v1, "render", render)
    code = finding_v1._main(["write", "--repo", str(repo), "--out", str(out), "--draft",
                             str(draft), "--rebuild", str(rebuild), "--reference",
                             str(reference)])
    assert code == 0
    assert calls == [{"rebuild": FAIL, "reference": PASS}], calls
    finding = json.loads((out / "BH-0001.json").read_text(encoding="utf-8"))
    assert finding["draft"] == real(draft.read_text(encoding="utf-8"),
                                    {"rebuild": FAIL, "reference": PASS})
    assert FAIL["message"] in finding["draft"]


def proxy_on(make_repo, tmp_path):
    repo = make_repo({"a.py": ""}, origin=ORIGIN)
    env, targets = home_env(tmp_path)
    stub, stub_base, stub_log = start_stub(tmp_path, [])
    write_targets(targets, {"uat": {"url": stub_base + "/api"}})
    log = tmp_path / "proxy.jsonl"
    proxy, base = start_proxy(repo, "uat", env, log)
    return proxy, stub, base, stub_log, log


def get(base, path):
    host, port = base.removeprefix("http://").split(":")
    conn = http.client.HTTPConnection(host, int(port), timeout=10)
    try:
        conn.request("GET", path)
        resp = conn.getresponse()
        return resp.status, resp.read().decode()
    finally:
        conn.close()


def answers(make_repo, tmp_path, paths):
    proxy, stub, base, stub_log, log = proxy_on(make_repo, tmp_path)
    try:
        got = {path: get(base, path) for path in paths}
    finally:
        stop(proxy, stub)
    return got, entries(stub_log), entries(log)


def test_a_percent_made_by_nfkc_is_decoded(make_repo, tmp_path):
    climbs = ["/%ef%bc%85%32%65%ef%bc%85%32%65/x", "/%25ef%25bc%2585%32%65%25ef%25bc%2585%32%65/x"]
    got, reached, _ = answers(make_repo, tmp_path, climbs)
    for path, (status, _) in got.items():
        assert status == 400, (path, status)
    assert reached == []


def test_slash_lookalikes_end_a_segment(make_repo, tmp_path):
    climbs = ["/..%e2%88%95x", "/..%e2%81%84x", "/..%e2%a7%b8x", "/..%e2%88%96x",
              "/..%e2%a7%b9x", "/a%e2%88%95..%e2%88%95..%e2%88%95x"]
    got, reached, _ = answers(make_repo, tmp_path, [*climbs, "/a%e2%88%95b"])
    for path in climbs:
        assert got[path][0] == 400, (path, got[path])
    assert got["/a%e2%88%95b"][0] != 400
    assert [e["path"] for e in reached] == ["/api/a%e2%88%95b"]


def test_single_dots_and_harmless_u_escapes_pass(make_repo, tmp_path):
    passing = ["/x/.;v=1", "/a/./b", "/a/.%20/b", "/d/%25u0041", "/%u0041"]
    refused = ["/a/.../b", "/..;/x", "/..%20/x", "/%u002e%u002e/x", "/%25u002e%25u002e/x",
               "/%u2215..%u2215x", "/%ud800"]
    got, reached, _ = answers(make_repo, tmp_path, [*passing, *refused])
    for path in passing:
        assert got[path][0] != 400, (path, got[path])
    for path in refused:
        assert got[path][0] == 400, (path, got[path])
    assert len(reached) == len(passing), [e["path"] for e in reached]


def test_a_refusal_names_its_reason(make_repo, tmp_path):
    deep = "/a" + "%" + "25" * 11 + "41"
    cases = {"/a/.../secretdir": "dots", deep: "10 rounds", "/a/%c0%aesecretdir": "decoder",
             "/a/%ud800secretdir": "decoder"}
    got, reached, logged = answers(make_repo, tmp_path, list(cases))
    assert reached == []
    errors = {}
    for path, word in cases.items():
        status, body = got[path]
        assert status == 400, (path, status)
        error = json.loads(body)["error"]
        assert word in error, (path, error)
        assert "secretdir" not in error and "2525" not in error, error
        errors[path] = error
    assert len({errors[p] for p in ("/a/.../secretdir", deep, "/a/%c0%aesecretdir")}) == 3
    notes = [e.get("note", "") for e in logged]
    for error in errors.values():
        assert error in notes, (error, notes)
