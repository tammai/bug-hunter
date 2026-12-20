import json
import os
import shutil
import time

import pytest
from test_q2_leak_tickets import _target

LISTENER = "http://127.0.0.1:9"


def test_a_long_zero_run_is_masked_and_scanned_in_linear_time():
    from drafts import leaks
    from live_proxy import _masker

    mask = _masker(_target("http://localhost:5000", {}), LISTENER)

    def masked(size: int) -> float:
        runs = []
        for _ in range(2):
            start = time.perf_counter()
            mask(b"0" * size)
            runs.append(time.perf_counter() - start)
        return min(runs)

    # Four times the body costs about four times as much; a quadratic pattern costs sixteen.
    small, large = masked(250_000), masked(1_000_000)
    assert large <= 6 * small + 0.02 and large < 2.0, (small, large)
    start = time.perf_counter()
    leaks("0" * 200_000, _target("http://localhost:5000", {}))
    assert time.perf_counter() - start < 1.0
    mask = _masker(_target("http://localhost:5000", {}), LISTENER)
    for text in (b"see 0.0.0.0:5000 end", b"see 00.0.0.0:5000 end"):
        assert b"<target>" in mask(text), text
    for text in (b"see 0.0.0.0.0:5000 end", b"see 10.0.0.0:5000 end", b"see 1.0.0.0:5000 end"):
        assert mask(text) == text, text


@pytest.mark.parametrize("host", ["2130706433", "017700000001"])
def test_an_integer_loopback_target_is_still_masked_and_refused_in_its_own_spelling(host):
    from drafts import leaks
    from live_proxy import _masker

    target = _target(f"http://{host}:5000", {})
    text = f"see {host}:5000 end"
    assert leaks(text, target), host
    assert _masker(target, LISTENER)(text.encode()) == b"see <target> end"


def test_set_line_name_of_an_account_whose_login_is_its_own_name_in_any_case():
    from drafts import leaks

    for login in ("ops42x", "OPS42X", "Ops42x"):
        own = _target("http://localhost:5000", {"ops42x": {"Authorization": f"Bearer {login}"}})
        assert leaks("Set before running: `BASE`, `OPS42X_AUTH`: a header\n", own) == [], login
    key = _target("http://localhost:5000", {"k9x2qz": {"X-Key": "k9x2qz"}})
    assert leaks("Set before running: `BASE`, `K9X2QZ_AUTH`: a header\n", key) == []
    member = _target("http://localhost:5000", {"member": {"Cookie": "member_auth=sunflower"}})
    assert leaks("Set before running: `BASE`, MEMBER_AUTH is sunflower\n", member)


def test_list_number_after_markup_on_the_is_line_is_found():
    from drafts import leaks

    target = _target("http://localhost:5000")
    for text in ("The password is: **1. member**", "The password is: <b>1. member"):
        assert leaks(text, target), text


def test_nested_eval_frames_and_spaced_absolute_paths_are_dropped():
    import browser

    for line in ("at eval (eval at f (eval at g (file.js:1:1)), <anonymous>:1:1)",
                 "at foo (/Users/a b/bin/node:1:1)", "at foo (/a b/x.js?v=1:1:1)"):
        assert browser._frame(line), line
    assert not browser._frame("at time (12/19/2026 10:30:45)")


def test_placeholder_stripping_the_accounts_own_scheme_is_blanked():
    from drafts import leaks

    own = _target("http://localhost:5000", {"ops42x": {"Authorization": "ApiKey OPS42X"}})
    assert leaks('echo "${OPS42X_AUTH#ApiKey }"', own) == []


def test_status_reason_and_header_names_are_masked(tmp_path):
    import threading
    import urllib.error
    import urllib.request
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    import live_proxy

    class Upstream(BaseHTTPRequestHandler):
        def log_message(self, *args: object) -> None:
            pass

        def do_GET(self) -> None:
            host = self.headers["Host"]
            self.send_response(401, f"Invalid token 48213977 at {host}")
            self.send_header(f"X-48213977-{host.partition(':')[0]}", "1")
            self.send_header("X-Plain", "1")
            self.send_header("Content-Length", "0")
            self.end_headers()

    upstream = ThreadingHTTPServer(("127.0.0.1", 0), Upstream)
    threading.Thread(target=upstream.serve_forever, daemon=True).start()
    target = {"url": f"http://127.0.0.1:{upstream.server_address[1]}",
              "accounts": {"api": {"X-Api-Key": "48213977"}}, "writes": False, "refresh": False}
    url = [""]
    handler = live_proxy._handler(target, tmp_path / "log.jsonl", 10, 1000.0,
                                  [time.monotonic(), 0], url)
    proxy = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    url[0] = f"http://127.0.0.1:{proxy.server_address[1]}"
    threading.Thread(target=proxy.serve_forever, daemon=True).start()
    try:
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(url[0] + "/x", timeout=10)
        reason, names = error.value.reason, list(error.value.headers.keys())
    finally:
        proxy.shutdown()
        proxy.server_close()
        upstream.shutdown()
        upstream.server_close()
    assert error.value.code == 401
    assert "48213977" not in reason and "127.0.0.1" not in reason, reason
    assert not any("48213977" in n or "127" in n for n in names), names
    assert "X-Plain" in names, names


@pytest.mark.skipif(os.name == "nt", reason="needs symlinks")
def test_secrets_scan_without_dir_fd_finds_plain_files_and_skips_linked_folders(
        make_repo, tmp_path, monkeypatch):
    import secrets_scan

    monkeypatch.setattr(os, "supports_dir_fd", set())
    password = "Xq7" + "Lz9" + "Wv4" + "Pm2"
    repo = make_repo({"cfg/.env": f"DB_PASSWORD={password}\n"})
    assert password in json.dumps(secrets_scan._scan_file(repo, "cfg/.env", True))

    elsewhere = tmp_path / "elsewhere"
    shutil.move(repo / "cfg", elsewhere)
    (repo / "cfg").symlink_to(elsewhere, target_is_directory=True)
    assert secrets_scan._scan_file(repo, "cfg/.env", True) == []
