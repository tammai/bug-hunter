import json
import os
import random
import shutil
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from test_q2_leak_tickets import _target

LISTENER = "http://127.0.0.1:9"


def test_escapes_of_any_kind_or_depth_before_a_short_loopback_form_are_masked():
    from drafts import leaks
    from live_proxy import _masker

    target = _target("http://localhost:5000", {})
    mask = _masker(target, LISTENER)
    for text in ("see \\40127.1:5000 end", "see \\400:5000 end", "see =20127.1:5000 end",
                 "see %" + "25" * 16 + "20127.1:5000 end",
                 "see %" + "25" * 30 + "20127.1:5000 end"):
        out = mask(text.encode()).decode("latin-1")
        assert "127.1:5000" not in out and "0:5000" not in out, (text, out)
        assert "<target>" in out, (text, out)
        assert leaks(text, target), text
    for text in ("took 10:5000 ms", "version 20.0:5000", "see 192.168.127.1:5000 end"):
        assert mask(text.encode()) == text.encode(), text


def test_masker_cost_on_digit_dense_bodies_stays_near_a_domain_targets():
    from live_proxy import _masker

    accounts = {"member": {"Cookie": "member_auth=sunflower"}}
    body = "".join(random.Random(1).choice("0123456789.:") for _ in range(1_000_000)).encode()

    def cost(url: str) -> float:
        mask = _masker(_target(url, accounts), LISTENER)
        runs = []
        for _ in range(2):
            start = time.perf_counter()
            mask(body)
            runs.append(time.perf_counter() - start)
        return min(runs)

    loopback, domain = cost("http://localhost:5000"), cost("http://uat.acme.test")
    assert loopback <= 6 * domain, (loopback, domain)


def test_octal_0127_target_is_not_loopback():
    from drafts import leaks
    from live_proxy import _place

    target = _target("http://0127.0.0.1:5000", {})
    assert leaks("see localhost:5000 end", target) == []
    assert leaks("see 0127.0.0.1 end", target)
    assert _place(target)[1] == "0127.0.0.1"
    for url in ("http://0177.0.0.1:5000", "http://127.1:5000"):
        assert _place(_target(url, {}))[1] == "loopback", url
        assert leaks("see localhost:5000 end", _target(url, {})), url


def _head_through_proxy(tmp_path: Path, length: str, accounts: dict) -> list[str]:
    import live_proxy

    class Upstream(BaseHTTPRequestHandler):
        def log_message(self, *args: object) -> None:
            pass

        def do_HEAD(self) -> None:
            self.send_response(200)
            self.send_header("Content-Length", length)
            self.end_headers()

    upstream = ThreadingHTTPServer(("127.0.0.1", 0), Upstream)
    threading.Thread(target=upstream.serve_forever, daemon=True).start()
    host = f"127.0.0.1:{upstream.server_address[1]}"
    target = {"url": f"http://{host}", "accounts": accounts, "writes": False, "refresh": False}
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


def test_head_content_length_equal_to_a_numeric_login_is_masked(tmp_path):
    accounts = {"api": {"X-Api-Key": "48213977"}}
    got = _head_through_proxy(tmp_path, "48213977", accounts)
    assert not any("48213977" in value for value in got), got
    assert _head_through_proxy(tmp_path, "1234", accounts) == ["1234"]


def test_valueless_placeholders_and_set_line_field_names_are_not_logins():
    from drafts import leaks

    own = _target("http://localhost:5000", {"ops42x": {"Authorization": "Bearer OPS42X"}})
    setup = "Set before running: `BASE` (the dev URL), `OPS42X_AUTH` (a header)\n\n"
    for step in ('curl -H "${OPS42X_AUTH:?}" "$BASE/x"', 'curl -H "${OPS42X_AUTH:-}" "$BASE/x"',
                 'curl -H "${OPS42X_AUTH?}" "$BASE/x"', 'echo "${OPS42X_AUTH#Bearer }"'):
        assert leaks(setup + step + "\n", own) == [], step
    described = "Set before running: `BASE`, `OPS42X_AUTH`: a header that logs in as ops42x\n"
    assert leaks(described, own) == []

    member = _target("http://localhost:5000", {"member": {"Cookie": "member_auth=sunflower"}})
    assert leaks('echo "${MEMBER_AUTH:-sunflower}"', member)
    assert leaks("Set before running: `BASE`, `MEMBER_AUTH`: sunflower\n", member)


def test_set_line_name_without_backticks_in_documented_form_passes():
    from drafts import leaks

    target = _target("http://localhost:5000")
    assert leaks("Set before running: `BASE`, MEMBER_AUTH (member's login header)\n",
                 target) == []
    for line in ("Set before running: `BASE`, MEMBER_AUTH=member\n",
                 "Set before running: `BASE`, `MEMBER_AUTH` - member's login header\n"):
        assert leaks(line, target), line


def test_doubly_json_escaped_empty_pair_ends_the_login_look():
    from drafts import leaks

    target = _target("http://localhost:5000")
    assert leaks(r'{"a":"password=\\\"\\\" member"}', target) == []
    assert leaks(r'{"a":"password=\\\"member\\\""}', target)


def test_login_after_blank_line_list_number_quoted_gt_many_attributes_or_input_value():
    from drafts import leaks

    target = _target("http://localhost:5000")
    for text in ("The password is:\n\n1. member", "The password is: 1. member",
                 'The password is: <span title="a>b">member</span>',
                 '<input name="password" a b c d e value="member">',
                 'The password is: <input value="member">'):
        assert leaks(text, target), text


def test_frame_filter_keeps_dates_and_bare_eval_text():
    import browser

    assert not browser._frame("at time (12/19/2026 10:30:45)")
    assert not browser._frame("at a (eval at <anything>)")
    assert browser._frame("at eval (eval at foo (file.js:1:1), <anonymous>:1:1)")
    assert browser._frame("at foo (/Users/a b/file.js:1:1)")


@pytest.mark.skipif(os.open not in os.supports_dir_fd, reason="needs os.open with dir_fd")
def test_secrets_scan_never_follows_a_folder_swapped_to_a_link(make_repo, tmp_path,
                                                               monkeypatch):
    import secrets_scan

    password = "Xq7" + "Lz9" + "Wv4" + "Pm2"
    repo = make_repo({"cfg/.env": f"DB_PASSWORD={password}\n"})
    assert secrets_scan._scan_file(repo, "cfg/.env", True)

    elsewhere = tmp_path / "elsewhere"
    shutil.move(repo / "cfg", elsewhere)
    (repo / "cfg").symlink_to(elsewhere, target_is_directory=True)
    # The link check ran before the swap and saw a plain folder.
    monkeypatch.setattr(os.path, "islink", lambda path: False)
    monkeypatch.setattr(os.path, "isjunction", lambda path: False)
    found = secrets_scan._scan_file(repo, "cfg/.env", True)
    assert password not in json.dumps(found), found
