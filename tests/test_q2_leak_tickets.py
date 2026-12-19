import json
import os
import shutil
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath

import pytest

LISTENER = "http://127.0.0.1:9"


def _target(url: str, accounts: dict | None = None) -> dict:
    return {"url": url,
            "accounts": {"member": {"Authorization": "Bearer member"}}
            if accounts is None else accounts}


def _upstream(bodies: dict[str, bytes]) -> ThreadingHTTPServer:
    class Upstream(BaseHTTPRequestHandler):
        def log_message(self, *args: object) -> None:
            pass

        def do_GET(self) -> None:
            data = bodies[self.path]
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Upstream)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def test_a_response_over_the_body_cap_is_refused_not_cut(monkeypatch, tmp_path):
    import live_proxy

    monkeypatch.setattr(live_proxy, "MAX_BODY", 1000)
    secret = "Zq8Wx7CeTk41"
    bodies: dict[str, bytes] = {}  # filled once the upstream's port is known
    upstream = _upstream(bodies)
    host = f"127.0.0.1:{upstream.server_address[1]}"
    # The login and the host start before byte 1000 and end after it.
    bodies["/big"] = (b"a" * 990 + f"Bearer {secret} at {host} ".encode()).ljust(1200, b"z")
    bodies["/small"] = f"Bearer {secret} at {host}".encode()
    target = {"url": f"http://{host}", "accounts": {"member": {"Authorization":
                                                               f"Bearer {secret}"}},
              "writes": False, "refresh": False}
    log = tmp_path / "proxy log.jsonl"
    url = [""]
    handler = live_proxy._handler(target, log, 10, 1000.0, [time.monotonic(), 0], url)
    proxy = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    url[0] = f"http://127.0.0.1:{proxy.server_address[1]}"
    threading.Thread(target=proxy.serve_forever, daemon=True).start()
    try:
        try:
            with urllib.request.urlopen(url[0] + "/big", timeout=10) as resp:
                status, body = resp.status, resp.read()
        except urllib.error.HTTPError as err:
            status, body = err.code, err.read()
        with urllib.request.urlopen(url[0] + "/small", timeout=10) as resp:
            small_status, small_body = resp.status, resp.read()
    finally:
        for server in (proxy, upstream):
            server.shutdown()
            server.server_close()
    assert status == 502, (status, body)
    assert secret[:3].encode() not in body and b"127.0.0.1" not in body, body
    assert b"Zq8" not in body and str(upstream.server_address[1]).encode() not in body
    entries = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert entries[0]["status"] == 502 and "over" in entries[0]["note"], entries
    assert small_status == 200 and small_body == b"<redacted> at <target>", small_body


@pytest.mark.skipif(os.name == "nt", reason="needs symlinks")
def test_manifests_under_a_linked_folder_are_not_read(make_repo, tmp_path):
    import scope
    from test_browser import LOCK, PACKAGE, browsers, detect

    root, outside = tmp_path / "root", tmp_path / "outside"
    (root / "app").mkdir(parents=True)
    outside.mkdir()
    manifest = json.dumps({"dependencies": {"express": "4"}})
    (outside / "package.json").write_text(manifest, encoding="utf-8")
    (root / "app" / "package.json").write_text(manifest, encoding="utf-8")
    (root / "web").symlink_to(outside, target_is_directory=True)
    tracked = {"app/package.json", "web/package.json"}
    assert scope._depends_on(root, tracked, PurePosixPath("app"), "express")
    assert not scope._depends_on(root, tracked, PurePosixPath("web"), "express")
    assert not scope._depends_on(root, tracked, PurePosixPath("web/src"), "express")

    repo = make_repo({"web/package.json": PACKAGE, "web/package-lock.json": LOCK})
    assert detect(repo, browsers(tmp_path))["available"] is True
    elsewhere = tmp_path / "elsewhere"
    shutil.move(repo / "web", elsewhere)
    (repo / "web").symlink_to(elsewhere, target_is_directory=True)
    found = detect(repo, browsers(tmp_path))
    assert found["available"] is False, found


@pytest.mark.skipif(os.name == "nt", reason="needs symlinks")
def test_a_spec_path_through_a_link_and_dotdot_is_refused(make_repo, tmp_path):
    import oracle
    from test_oracle import hunted_repo

    repo = hunted_repo(make_repo)
    (repo / "sub").mkdir()
    assert oracle.build(str(repo), Path(f"{repo}/sub/../spec"))["parts"]

    elsewhere = tmp_path / "elsewhere"
    (elsewhere / "inner").mkdir(parents=True)
    shutil.move(repo / "spec", elsewhere / "spec")
    (repo / "link").symlink_to(elsewhere / "inner", target_is_directory=True)
    spec = Path(f"{repo}/link/../spec")
    assert (spec / "criteria.lock.json").is_file()  # the OS reads it from outside the repo
    with pytest.raises(oracle.BadOracle):
        oracle.build(str(repo), spec)


def test_every_loopback_address_is_the_local_target():
    from drafts import leaks
    from live_proxy import _masker

    target = _target("http://localhost:5000")
    mask = _masker(target, LISTENER)
    for spelling in ("127.0.0.2:5000", "127.1.2.3:5000", "0127.000.000.002:5000",
                     "127.2:5000", "[::]:5000", "[0:0::0]:5000", "[::ffff:127.0.0.2]:5000",
                     "[::ffff:7f00:2]:5000"):
        text = f"see {spelling} end"
        assert leaks(text, target), spelling
        out = mask(text.encode()).decode("latin-1")
        assert leaks(out, target) == [] and "<target>" in out, (spelling, out)
        assert mask(f"go http://{spelling}/x".encode()) == f"go {LISTENER}/x".encode(), spelling
    for text in ("see 128.0.0.1:5000", "see 127.0.0.2:5001", "std::vector<int> v;",
                 "version 127.0.0.2 shipped"):
        assert leaks(text, target) == [], text


def test_a_login_on_the_line_after_is_colon_counts():
    from drafts import leaks

    target = _target("http://localhost:5000")
    for text in ("the password is:\nmember", "The token was:\r\n  member"):
        assert leaks(text, target), text
    for text in ("the token was\nmember of the team", "the password is fine.\nmember"):
        assert leaks(text, target) == [], text


def test_unquoted_attributes_between_name_and_value():
    from drafts import leaks

    target = _target("http://localhost:5000")
    for text in ("<input name=password type=text value=member>",
                 "<input name=password id=pw autocomplete=off value=member>"):
        assert leaks(text, target), text
    assert leaks("<input name=role type=text value=member>", target) == []


def test_tab_or_line_break_before_userinfo_is_not_routed():
    from live_proxy import _masker

    mask = _masker(_target("http://localhost:5000", {}), LISTENER)
    for gap in ("\t", "\n", "\r"):
        out = mask(f"go http://localhost:5000{gap}@evil.test/ now".encode())
        assert LISTENER.encode() not in out and b"localhost" not in out, (gap, out)
        assert b"<target>" in out, (gap, out)
    assert mask(b"go http://localhost:5000/x\tnext") == f"go {LISTENER}/x\tnext".encode()


def test_account_placeholders_are_never_a_login():
    from drafts import leaks

    own = _target("http://localhost:5000", {"ops42x": {"Authorization": "Bearer OPS42X"}})
    assert leaks('curl -H "$OPS42X_AUTH" "$BASE/x"', own) == []
    assert leaks("ACCEPT_ACCOUNT_OPS42X=1", own, replay=True) == []
    assert leaks("the token OPS42X", own)
    other = _target("http://localhost:5000", {
        "member": {"Authorization": "Bearer ADMIN7"},
        "admin7": {"Authorization": "Bearer qwxzkvbnmtpl"}})
    assert leaks('curl -H "$ADMIN7_AUTH" "$BASE/x"', other) == []
    assert leaks("ACCEPT_ACCOUNT_ADMIN7=1", other, replay=True) == []
    assert leaks("the token ADMIN7", other)


def test_news_scheme_is_not_a_default_port_url():
    from drafts import leaks

    target = _target("http://localhost", {})
    for text in ("news://localhost/x", "snews://localhost/x"):
        assert leaks(text, target) == [], text
    for text in ("http://localhost/x", "ws://localhost/x", "git+http://localhost/x",
                 "-http://localhost/x"):
        assert leaks(text, target), text


def test_an_empty_value_ends_the_login_look():
    from drafts import leaks

    target = _target("http://localhost:5000")
    for text in ('password="" member', '"password": "", "role": "member"'):
        assert leaks(text, target) == [], text
    for text in ('password="member"', "password = member"):
        assert leaks(text, target), text


def test_only_stack_frames_are_dropped_from_browser_errors():
    import browser

    text = ("Error: expect(received).toHaveCount(expected)\n"
            "at least 3 rows expected\n"
            "    at Object.<anonymous> (/x/spec.js:4:5)\n"
            "    at /x/spec.js:4:5\n"
            "    at async Promise.all (index 0)\n")
    kept = browser._kept(text).split("\n")
    assert "at least 3 rows expected" in kept, kept
    assert not any(line.startswith("at ") and line != "at least 3 rows expected"
                   for line in kept), kept
