import json
import os
import shutil
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from conftest import run_script
from test_q2_leak_tickets import _target

LISTENER = "http://127.0.0.1:9"


def test_masker_hides_short_loopback_after_double_encoded_escapes():
    from drafts import leaks
    from live_proxy import _masker

    target = _target("http://localhost:5000", {})
    mask = _masker(target, LISTENER)
    for text in ("see %2520127.1:5000 end", "see %252520127.1:5000 end",
                 "see %2520127.0.1:5000 end", "see \\U00000020127.1:5000 end",
                 "see %25200.0.0.0:5000 end"):
        out = mask(text.encode()).decode("latin-1")
        assert "127.1:5000" not in out and "127.0.1:5000" not in out, (text, out)
        assert "0.0.0.0:5000" not in out and "<target>" in out, (text, out)
        assert leaks(text, target), text
    assert mask(b"see 192.168.127.1:5000 end") == b"see 192.168.127.1:5000 end"


def test_octal_and_short_zero_loopback_forms_are_masked_and_refused():
    from drafts import leaks
    from live_proxy import _masker

    target = _target("http://localhost:5000", {})
    mask = _masker(target, LISTENER)
    for spelling in ("0177.0.0.1:5000", "0177.1:5000", "00177.0.0.2:5000", "0:5000",
                     "0.0:5000"):
        text = f"see {spelling} end"
        assert leaks(text, target), spelling
        out = mask(text.encode()).decode("latin-1")
        assert spelling not in out and "<target>" in out, (spelling, out)
    for text in ("took 10:5000 ms", "version 20.0:5000", "at 30:50001"):
        assert mask(text.encode()) == text.encode(), text
        assert leaks(text, target) == [], text


@pytest.mark.parametrize("url", ["http://127.0.0.2:5000", "http://0.0.0.0:5000",
                                 "http://[::]:5000", "http://127.9.8.7:5000"])
def test_a_target_at_any_loopback_address_counts_as_localhost(url):
    from drafts import leaks
    from live_proxy import _masker, _place

    target = _target(url, {})
    assert leaks("curl http://localhost:5000/x", target), url
    assert leaks("see localhost:5000 end", target), url
    out = _masker(target, LISTENER)(b"see localhost:5000 end")
    assert b"localhost" not in out and b"<target>" in out, (url, out)
    assert _place(target) == _place(_target("http://localhost:5000", {}))


def test_link_with_userinfo_after_other_whitespace_is_masked_not_routed():
    from live_proxy import _masker

    mask = _masker(_target("http://localhost:5000", {}), LISTENER)
    for gap in ("\v", "\f", "\x1c", "\x1f", "\x85", "\u00a0", "\u2003", "\u3000"):
        out = mask(f"go http://localhost:5000{gap}@evil.test/ now".encode())
        assert LISTENER.encode() not in out and b"localhost" not in out, (gap, out)
        assert b"<target>" in out, (gap, out)
    assert mask(b"go http://localhost:5000/x next") == f"go {LISTENER}/x next".encode()


def _head_upstream(length: str) -> ThreadingHTTPServer:
    class Upstream(BaseHTTPRequestHandler):
        def log_message(self, *args: object) -> None:
            pass

        def do_HEAD(self) -> None:
            self.send_response(200)
            self.send_header("Content-Length", length)
            self.end_headers()

    server = ThreadingHTTPServer(("127.0.0.1", 0), Upstream)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def _head_through_proxy(tmp_path: Path, length: str) -> list[str]:
    import live_proxy

    upstream = _head_upstream(length)
    host = f"127.0.0.1:{upstream.server_address[1]}"
    target = {"url": f"http://{host}", "accounts": {}, "writes": False, "refresh": False}
    url = [""]
    handler = live_proxy._handler(target, tmp_path / "log.jsonl", 10, 1000.0,
                                  [time.monotonic(), 0], url)
    proxy = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    url[0] = f"http://127.0.0.1:{proxy.server_address[1]}"
    threading.Thread(target=proxy.serve_forever, daemon=True).start()
    try:
        request = urllib.request.Request(url[0] + "/x", method="HEAD")
        with urllib.request.urlopen(request, timeout=10) as resp:
            return resp.headers.get_all("Content-Length") or []
    finally:
        proxy.shutdown()
        proxy.server_close()
        upstream.shutdown()
        upstream.server_close()


def test_head_reply_forwards_only_a_numeric_content_length(tmp_path):
    assert _head_through_proxy(tmp_path, "1234") == ["1234"]
    got = _head_through_proxy(tmp_path, "uat.acme.test")
    assert not any("uat" in value or "acme" in value for value in got), got


def test_own_accounts_auth_named_field_keeps_its_context():
    from drafts import leaks

    target = _target("http://localhost:5000", {"member": {"Cookie": "member_auth=sunflower"}})
    for text in ('curl -b "member_auth=sunflower" "$BASE/x"', "MEMBER_AUTH=sunflower",
                 "member_auth: sunflower"):
        assert leaks(text, target), text
    assert leaks('curl -H "$MEMBER_AUTH" "$BASE/x"', target) == []


def test_set_before_running_line_names_auth_variables_without_dollar():
    from drafts import leaks

    own = _target("http://localhost:5000", {"ops42x": {"Authorization": "Bearer OPS42X"}})
    draft = ("# Title\nSet before running: `BASE` (the dev URL), `OPS42X_AUTH` (a header that "
             "logs in as ops42x)\n\ncurl -H \"$OPS42X_AUTH\" \"$BASE/x\"\n")
    assert leaks(draft, own) == []
    replay = "# Title\nSet before running: `BASE`, `ACCEPT_ACCOUNT_OPS42X` (a header)\n"
    assert leaks(replay, own, replay=True) == []
    assert leaks(draft + "then send OPS42X_AUTH again\n", own)
    assert leaks(draft.replace("Set before running:", "Set before running: OPS42X,"), own)
    other = _target("http://localhost:5000", {
        "member": {"Authorization": "Bearer ADMIN7"},
        "admin7": {"Authorization": "Bearer qwxzkvbnmtpl"}})
    assert leaks("Set before running: `BASE`, `ADMIN7_AUTH`\n", other) == []


def test_login_after_boolean_attribute_tag_or_list_number_is_found():
    from drafts import leaks

    target = _target("http://localhost:5000")
    for text in ('<input name="password" required value="member">',
                 "<input name=password disabled value=member>",
                 "The password is: <code>member</code>", "The password is:<br>\nmember",
                 "The password is:\n1. member", "The token was: </b>member"):
        assert leaks(text, target), text
    for text in ('<input name="role" required value="member">',
                 "The password is: <code>hidden</code> for every member"):
        assert leaks(text, target) == [], text


def test_json_escaped_empty_pair_ends_the_login_look():
    from drafts import leaks

    target = _target("http://localhost:5000")
    for text in ('{"cmd":"password=\\"\\" member"}', "{'cmd':'password=\\'\\' member'}"):
        assert leaks(text, target) == [], text
    assert leaks('{"cmd":"password=\\"member\\""}', target)


def test_frame_filter_shapes_and_linear_cost():
    import browser

    text = ("Error: expect(received).toBe(expected)\n"
            "at 12/19/2026 10:30:45\n"
            "    at eval (eval at foo (file.js:1:1), <anonymous>:1:1)\n"
            "    at Object.<anonymous> (/x/my spec.js:4:5)\n")
    kept = browser._kept(text).split("\n")
    assert "at 12/19/2026 10:30:45" in kept, kept
    assert not any(line.startswith("at eval") or line.startswith("at Object")
                   for line in kept), kept
    hostile = "\n".join(["at a" + " (/" * 98] * 2000)
    start = time.perf_counter()
    browser._lines(hostile)
    assert time.perf_counter() - start < 1.0


@pytest.mark.skipif(os.name == "nt", reason="needs symlinks")
def test_secrets_scan_never_reads_through_a_linked_folder(make_repo, tmp_path):
    password = "Xq7" + "Lz9" + "Wv4" + "Pm2"
    line = f"DB_PASSWORD={password}\n"
    repo = make_repo({"cfg/.env": line})
    result = run_script("secrets_scan", repo)
    assert result.returncode == 0, result.stderr
    assert any(f["path"] == "cfg/.env" for f in json.loads(result.stdout))

    elsewhere = tmp_path / "elsewhere"
    shutil.move(repo / "cfg", elsewhere)
    (repo / "cfg").symlink_to(elsewhere, target_is_directory=True)
    result = run_script("secrets_scan", repo)
    assert result.returncode == 0, result.stderr
    assert not any(f["path"] == "cfg/.env" for f in json.loads(result.stdout)), result.stdout


@pytest.mark.skipif(os.name != "nt", reason="drive-relative paths exist only on Windows")
def test_drive_relative_spec_through_a_junction_is_refused(make_repo, tmp_path, monkeypatch):
    import subprocess

    import oracle
    from test_oracle import hunted_repo

    repo = hunted_repo(make_repo)
    elsewhere = tmp_path / "elsewhere"
    (elsewhere / "inner").mkdir(parents=True)
    shutil.move(repo / "spec", elsewhere / "spec")
    subprocess.run(["cmd", "/c", "mklink", "/J", str(repo / "link"), str(elsewhere / "inner")],
                   check=True, capture_output=True)
    other = next((f"{d}:\\" for d in "DEFGHIJ" if d != repo.drive[0] and
                  os.path.isdir(f"{d}:\\")), None)
    if other is None:
        pytest.skip("needs a second drive")
    monkeypatch.chdir(repo)  # the drive's own working folder is the repo
    monkeypatch.chdir(other)
    spec = Path(f"{repo.drive}link\\..\\spec")
    with pytest.raises(oracle.BadOracle):
        oracle.build(str(repo), spec)
