import json
import os
import subprocess
from pathlib import Path

from conftest import rmtree, run_script

GOOD = """# Sort puts B10 before B2

## What happens
`backlog.py next` picks B10 first.

## Steps to reproduce
```
$ python3 backlog.py next backlog.md
B10
```

## Expected
B2.

## Root cause
`scripts/backlog.py`, `next_slice`, lines 40–44: sorts IDs as strings.
"""


def test_dir_is_outside_target_named_after_origin(make_repo, fake_gh, tmp_path):
    env, _ = fake_gh
    home = Path(env["HOME"])
    for origin in (
        "https://github.com/tammai/sdlc.git",
        "git@github.com:tammai/sdlc.git",
        "ssh://git@github.com/tammai/sdlc",
    ):
        repo = make_repo({"a.py": ""}, origin=origin)
        result = run_script("drafts", "dir", repo, env=env)
        assert result.returncode == 0, result.stderr
        want = home / ".bug-hunter" / "github.com" / "tammai" / "sdlc" / "drafts"
        assert result.stdout.strip() == str(want)
        assert str(repo) not in result.stdout
        rmtree(repo)

    repo = make_repo({"a.py": ""})
    result = run_script("drafts", "dir", repo, env=env)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == str(home / ".bug-hunter" / "local" / "my repö" / "drafts")


def test_next_number_sorts_numerically(tmp_path):
    drafts = tmp_path / "drafts ü"
    assert run_script("drafts", "next", drafts).stdout.strip() == "01"
    assert not drafts.exists()

    drafts.mkdir()
    assert run_script("drafts", "next", drafts).stdout.strip() == "01"
    for name in ("01.md", "09.md", ".DS_Store", "posted.json", "notes.md"):
        (drafts / name).write_text("x", encoding="utf-8")
    assert run_script("drafts", "next", drafts).stdout.strip() == "10"
    (drafts / "10.md").write_text("x", encoding="utf-8")
    (drafts / "2.md").write_text("x", encoding="utf-8")
    assert run_script("drafts", "next", drafts).stdout.strip() == "11"


def test_check_enforces_fixed_format(tmp_path):
    def check(text: str, name: str = "01.md"):
        path = tmp_path / name
        path.write_bytes(text.encode("utf-8"))
        return run_script("drafts", "check", path)

    assert check(GOOD).returncode == 0
    assert check(GOOD.replace("\n", "\r\n"), "crlf.md").returncode == 0

    no_title = check(GOOD.replace("# Sort puts B10 before B2\n", ""))
    assert no_title.returncode == 1 and "title" in no_title.stdout

    missing = check(GOOD.replace("## Expected\nB2.\n", ""))
    assert missing.returncode == 1 and "Expected" in missing.stdout

    swapped = GOOD.replace("## What happens", "## TMP").replace("## Expected", "## What happens")
    out_of_order = check(swapped.replace("## TMP", "## Expected"))
    assert out_of_order.returncode == 1 and "order" in out_of_order.stdout

    empty = check(GOOD.replace("B2.\n", ""))
    assert empty.returncode == 1 and "Expected" in empty.stdout and "empty" in empty.stdout

    no_output = check(GOOD.replace("```\n", ""))
    assert no_output.returncode == 1 and "code block" in no_output.stdout

    both = check(GOOD.replace("B2.\n", "").replace("```\n", ""))
    assert both.returncode == 1 and len(both.stdout.strip().splitlines()) == 2

    empty_file = check("", "empty.md")
    assert empty_file.returncode == 1

    gone = run_script("drafts", "check", tmp_path / "nope.md")
    assert gone.returncode == 1 and "Traceback" not in gone.stderr


def test_dir_names_never_collide_or_escape(make_repo, fake_gh):
    env, _ = fake_gh
    seen = set()
    for origin in (
        "https://github.com/acme-web/api.git",
        "https://github.com/acme/web-api.git",
        "https://gitlab.example/acme/web-api.git",
        "ssh://git@gitlab.example:2222/group/sub/web-api.git",
    ):
        repo = make_repo({"a.py": ""}, origin=origin)
        result = run_script("drafts", "dir", repo, env=env)
        assert result.returncode == 0, result.stderr
        seen.add(result.stdout.strip())
        rmtree(repo)
    assert len(seen) == 4

    for origin in ("git@github.com:../../etc.git", "https://github.com/a/./b"):
        repo = make_repo({"a.py": ""}, origin=origin)
        result = run_script("drafts", "dir", repo, env=env)
        assert result.returncode == 1 and "Traceback" not in result.stderr
        rmtree(repo)

    repo = make_repo({"a.py": ""})
    no_git = {**env, "PATH": str(Path(env["HOME"]) / "no bin")}
    result = run_script("drafts", "dir", repo, env=no_git)
    assert result.returncode == 1 and "git" in result.stderr and "Traceback" not in result.stderr


def test_check_rejects_empty_title_and_ignores_headings_in_output(tmp_path):
    path = tmp_path / "01.md"
    path.write_text(GOOD.replace("# Sort puts B10 before B2", "#   "), encoding="utf-8")
    result = run_script("drafts", "check", path)
    assert result.returncode == 1 and "title" in result.stdout

    fenced = GOOD.replace("B10\n```", "B10\n## Expected\n## Root cause\n```")
    path.write_text(fenced, encoding="utf-8")
    result = run_script("drafts", "check", path)
    assert result.returncode == 0, result.stdout


def test_check_reads_fences_as_commonmark_does(tmp_path):
    # A Python 3.11+ traceback in the pasted output: its indented `~~~~^^^^` caret line used to
    # toggle the fence, hiding Expected and Root cause (python-markdown2, B0 run 1).
    traceback = ("Traceback (most recent call last):\n"
                 "    sys.exit(main(sys.argv))\n"
                 "             ~~~~^^^^^^^^^^\n"
                 "~~~ not a closer for a backtick fence\n"
                 "AttributeError: 'NoneType' object has no attribute 'encode'\n")
    path = tmp_path / "01.md"
    path.write_text(GOOD.replace("B10\n```", "B10\n" + traceback + "```"), encoding="utf-8")
    result = run_script("drafts", "check", path)
    assert result.returncode == 0, result.stdout


def test_check_rejects_the_owners_home_path(tmp_path):
    # python-markdown2, B0 run 7: a traceback in the output named C:\Users\<name>\AppData\...,
    # putting the owner's user name in a draft meant for a public issue.
    home = tmp_path / "Users" / "alice"
    home.mkdir(parents=True)
    env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)}
    path = tmp_path / "01.md"
    posix = home.as_posix()
    git_bash = "/" + posix[0].lower() + posix[2:] if posix[1:2] == ":" else posix
    for leak in (str(home) + os.sep + "tmp" + os.sep + "lib.py", git_bash.upper() + "/tmp/x"):
        path.write_text(GOOD.replace("B10\n```", f"B10\n  File \"{leak}\"\n```"),
                        encoding="utf-8")
        result = run_script("drafts", "check", path, env=env)
        assert result.returncode == 1 and "home folder" in result.stdout, (leak, result.stdout)
    path.write_text(GOOD, encoding="utf-8")
    assert run_script("drafts", "check", path, env=env).returncode == 0


LIVE = """# Order total accepts a negative quantity

Set before running: `BASE` (the dev or UAT URL), `ALICE_AUTH` (a normal user's login header).

## What happens
A negative quantity makes a negative total.

## Steps to reproduce
```
$ curl -sS -X POST "$BASE/api/orders" -H "$ALICE_AUTH" -d '{"qty": -1}'
{"total": -10}
$ curl -sS "$BASE/api/me" -H "Authorization: Bearer invented-bad-token"
{"error": "unauthorized"}
```

## Expected
400 for a quantity below 1.

## Root cause
`src/orders.js`, `createOrder`, lines 10–14: no lower bound on `qty`.
"""


def test_live_drafts_hide_host_and_credentials(make_repo, tmp_path):
    repo = make_repo({"a.py": ""}, origin="https://github.com/acme/shop.git")
    home = tmp_path / "home dir"
    env = dict(os.environ, HOME=str(home), USERPROFILE=str(home))
    targets = home / ".bug-hunter" / "github.com" / "acme" / "shop" / "targets.json"
    targets.parent.mkdir(parents=True)
    targets.write_text(json.dumps({"uat": {"url": "https://uat.acme.test:8443/api", "accounts": {
        "alice": {"Authorization": "Bearer Zq8Wx7CeTk41", "Cookie": "sid=Mm3Nn4Pp5"}}}}),
        encoding="utf-8")

    def check(text: str, target: str = "uat"):
        path = tmp_path / "draft.md"
        path.write_text(text, encoding="utf-8")
        return run_script("drafts", "check", path, "--repo", repo, "--target", target, env=env)

    assert check(LIVE).returncode == 0, check(LIVE).stdout
    assert check(LIVE, "http://localhost:3000").returncode == 0
    bad = [
        LIVE.replace('"$BASE/api/orders"', '"https://uat.acme.test:8443/api/orders"'),
        LIVE.replace('-H "$ALICE_AUTH"', '-H "X-Bug-Hunter-Account: alice"'),
        LIVE.replace("invented-bad-token", "Zq8Wx7CeTk41"),
        LIVE.replace('-H "$ALICE_AUTH"', '-H "Cookie: sid=Mm3Nn4Pp5"'),
        LIVE.replace("Set before running: `BASE` (the dev or UAT URL), ", "Set before running: "),
        LIVE.replace("Set before running:", "Set:"),
    ]
    for n, text in enumerate(bad):
        assert check(text).returncode != 0, n
    local = LIVE.replace('"$BASE/api/orders"', '"http://localhost:3000/api/orders"')
    assert check(local, "http://localhost:3000").returncode != 0

    plain = tmp_path / "plain.md"
    plain.write_text(LIVE.replace('"$BASE', '"https://uat.acme.test:8443'), encoding="utf-8")
    assert run_script("drafts", "check", plain, env=env).returncode == 0


ROLE_WORD_DRAFT = """# A whitespace-only task title is accepted

## What happens
A member creating a task with the title "   " gets 201; the reference answers 422.

## Steps to reproduce
Set before running: `BASE` (the dev or UAT URL), `MEMBER_AUTH` (a member's login header).
```
$ curl -s -o /dev/null -w '%{http_code}' -X POST "$BASE/api/tasks" -H "$MEMBER_AUTH" \
    -H 'Content-Type: application/json' -d '{"title": "   "}'
201
```

## Expected
422, as for an empty title: every member's task needs a real title.

## Root cause
`src/tasks.js`, `createTask`, lines 12–15: the title is no longer trimmed before the check.
"""


def test_login_value_that_is_a_common_word_only_counts_as_a_credential():
    from drafts import leaks

    target = {"url": "http://127.0.0.1:5000", "accounts": {
        "member": {"Authorization": "Bearer member"},
        "admin": {"Authorization": "Bearer 9fK2xQ7vL0pR3sT8"}}}
    assert leaks(ROLE_WORD_DRAFT, target) == []
    assert leaks("A basic member gets 201. Author: a member. Bypass: member, Inside: member.",
                 target) == []
    assert leaks("Set before running: `BASE`, `MEMBER_AUTH` (member's login header)\n",
                 target) == []
    # The credential itself still leaks: the header, and a secret-looking token on its own.
    assert leaks(ROLE_WORD_DRAFT.replace('"$MEMBER_AUTH"', '"Authorization: Bearer member"'),
                 target)
    assert leaks(ROLE_WORD_DRAFT.replace("422, as", "9fK2xQ7vL0pR3sT8 gets 422, as"), target)
    # The word alone, as any credential field echoes it.
    for echoed in ('{"access_token": "member"}', "--token=member", "password: `member`",
                   "<password>member</password>", '{"newPassword": ["member"]}'):
        assert leaks(echoed, target), echoed
    # A short token still counts in its longer encoded forms, as the proxy masks them.
    assert leaks("got a%2Fb%2Bc back", {"url": target["url"], "accounts": {
        "guest": {"Authorization": "Bearer a/b+c"}}})


def _target(url: str, value: str = "Bearer 9fK2xQ7vL0pR3sT8") -> dict:
    return {"url": url, "accounts": {"member": {"Authorization": value}}}


def test_word_login_after_a_value_key_or_is_is_a_credential():
    from drafts import leaks

    target = _target("http://127.0.0.1:5000", "Bearer member")
    for text in ('<input name="password" value="member">', '{"name":"token","value":"member"}',
                 "the password is member", "The token was `member`."):
        assert leaks(text, target), text
    for text in ('{"token": "x", "role": "member"}', "A basic member gets 201. Author: a member.",
                 "The token is member-scoped."):
        assert leaks(text, target) == [], text


def test_lowercase_random_token_login_counts_anywhere():
    from drafts import leaks

    assert leaks("The server answered qwxzkvbnmt in the body.",
                 _target("http://127.0.0.1:5000", "Bearer qwxzkvbnmt"))
    for word in ("member", "admin1", "editor"):
        assert leaks(f"A {word} gets 201.", _target("http://127.0.0.1:5000", f"Bearer {word}")) \
            == [], word


def test_host_behind_upper_cased_escapes_is_found():
    from drafts import leaks

    target = _target("http://ref")
    for text in (r"curl http:\X2F\X2Fref/x", r"curl http:\U002F\U002Fref/x"):
        assert leaks(text, target), text


def test_zero_padded_ipv4_host_is_found():
    from drafts import leaks

    target = _target("http://10.0.0.1:8080")
    for text in ("curl http://10.0.0.01:8080/x", "host 010.000.000.001"):
        assert leaks(text, target), text
    assert leaks("curl http://10.0.0.12:8080/x", target) == []


def test_other_spellings_of_an_ipv6_host_are_found():
    from drafts import leaks

    target = _target("http://[2001:db8::1]:8080")
    for text in ("host 2001:0db8:0:0:0:0:0:1", "curl http://[2001:db8:0::0001]:8080/x",
                 "seen a2001:db8::1 here"):
        assert leaks(text, target), text
    assert leaks("curl http://[2001:db8::12]:8080/x", target) == []


def test_other_loopback_spellings_with_the_port_are_found():
    from drafts import leaks

    target = _target("http://127.0.0.1:5000")
    for text in ("curl http://127.1:5000/x", "curl http://127.000.000.001:5000/x",
                 "curl http://[0:0:0:0:0:0:0:1]:5000/x", "curl http://0.0.0.0:5000/x"):
        assert leaks(text, target), text
    for text in ("the proxy at 127.0.0.1:50003", "curl http://127.1:5001/x"):
        assert leaks(text, target) == [], text


def test_default_port_loopback_target_is_found_either_way():
    from drafts import leaks

    assert leaks("curl http://localhost:80/x", _target("http://localhost"))
    assert leaks("curl http://localhost/api", _target("http://localhost:80"))
    assert leaks("curl http://localhost/api", _target("http://localhost:3000")) == []


def test_a_bad_origin_error_never_prints_the_url(make_repo):
    repo = make_repo({}, origin="https://user:s3cret-token@github.com/acme/../web.git")
    result = run_script("findings", "dir", repo)
    assert result.returncode == 1 and result.stderr.startswith("error:"), result.stderr
    assert "s3cret" not in result.stderr and "user" not in result.stderr
    assert "origin" in result.stderr


def test_drafts_folder_of_good_origins_is_unchanged():
    import drafts

    assert drafts._origin_parts("https://host/a/b.git") == ["host", "a", "b"]
    assert drafts._origin_parts("https://user:tok@host:8443/a/b") == ["host", "a", "b"]
    assert drafts._origin_parts("git@host:a/b.git") == ["host", "a", "b"]
    assert drafts._origin_parts("ssh://git@host:22/a/b") == ["host", "a", "b"]
    assert drafts._origin_parts("git@host:team/c#.git") == ["host", "team", "c#"]
    assert drafts._origin_parts("ssh://git@host/srv/a?b") == ["host", "srv", "a?b"]
    assert drafts._origin_parts("https://org@dev.azure.com/org/proj/_git/repo") == [
        "dev.azure.com", "org", "proj", "_git", "repo"]


def test_no_credential_reaches_the_drafts_folder(make_repo, fake_gh):
    env, _ = fake_gh
    for origin in ("https://user:p@ss@github.com/acme/web.git",
                   "https://github.com/acme/web.git?private_token=s3cret",
                   "https://github.com/acme/web.git#s3cret"):
        repo = make_repo({}, origin=origin)
        result = run_script("findings", "dir", repo, env=env)
        assert result.returncode == 0, result.stderr
        assert "ss@" not in result.stdout and "s3cret" not in result.stdout, origin
        assert result.stdout.strip().replace("\\", "/").endswith(
            "github.com/acme/web/audit"), result.stdout
        rmtree(repo)


def test_an_origin_with_userinfo_it_cant_delimit_is_refused(make_repo, fake_gh):
    env, _ = fake_gh
    for origin in ("user:p@ss@host:a/b", "https://ab/cd@github.com/acme/web",
                   "https://user:12/34@github.com/a/b", "https://ab/cd/ef@github.com/acme/web",
                   "https://user:12/a/b@host/x", "user:p/ss@host:a/b",
                   "user:p/ss@host:repo.git", "https://ab/cd@host/", "https://host/acme/w@b",
                   "https://ab/cd#ef@github.com/acme/web", "https://user:12/a?b@host/x"):
        repo = make_repo({}, origin=origin)
        result = run_script("findings", "dir", repo, env=env)
        assert result.returncode == 1 and result.stderr.startswith("error:"), origin
        for secret in ("ss@", "ab", "cd", "ef@", "user", "34", "b@host"):
            assert secret not in result.stdout + result.stderr.split(":", 1)[1], origin
        rmtree(repo)


def test_an_origin_that_could_leave_bug_hunter_on_windows_is_refused(make_repo, fake_gh):
    # Windows reads `\` as a separator, `D:` as a drive, `\\srv` as a UNC share and trims the
    # trailing dots and spaces of `.. ` and `...`: each would put the folder outside ~/.bug-hunter.
    import drafts

    env, _ = fake_gh
    for origin in ("git@host:D:/x", "https://host/\\\\srv\\share/x", "https://host/a/..\\..\\x",
                   "https://host/a/.. /x", "https://host/a/.../x", "https://host/a:b/x",
                   "https://ho\\st/a/b"):
        repo = make_repo({}, origin=origin)
        try:
            result = run_script("findings", "dir", repo, env=env)
            assert result.returncode == 1 and result.stdout == "", origin
            assert result.stderr.strip() == f"error: {drafts.NO_FOLDER}", origin
        finally:
            rmtree(repo)


def test_a_repo_with_no_origin_and_an_at_in_its_name_keeps_its_folder(tmp_path, fake_gh):
    env, _ = fake_gh
    repo = tmp_path / "me@work"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    result = run_script("findings", "dir", repo, env=env)
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip().replace("\\", "/").endswith("local/me@work/audit")
