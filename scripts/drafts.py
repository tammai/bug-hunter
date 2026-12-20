"""Where a repo's drafts live, the next draft number, and the fixed draft format check."""

import argparse
import html
import ipaddress
import re
import secrets
import socket
import subprocess
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path
from urllib.parse import unquote, urlsplit

JSON_LETTERS = {'"': '"', "\\": "\\", "/": "/", "b": "\b", "f": "\f", "n": "\n", "r": "\r",
                "t": "\t"}
# Either case of `u` and `x`: an escape upper-cased after escaping (`\U002F`, `\X2F`) still decodes.
JSON_ESCAPE = re.compile(r'\\([uU][0-9a-fA-F]{4}|["\\/bfnrt])')
HEX_ESCAPE = re.compile(r"\\[xX]([0-9a-fA-F]{2})")
ANSI = re.compile(r"\x1b\[[0-9;?]*[ -/]*[@-~]")  # terminal colour and cursor codes
MAX_DECODE_ROUNDS = 8
MAX_SPELLINGS = 256

SECTIONS = ["What happens", "Steps to reproduce", "Expected", "Root cause"]
DRAFT_NAME = re.compile(r"^(\d+)\.md$")
# The hunter's draft heredoc ends at its own `drafts.py delimiter` line; the old fixed one and
# the prompt's placeholder are what a hunter given no delimiter might write instead.
DRAFT_END = re.compile(r"BH_DRAFT_END(?:_[0-9a-f]+)?|<DRAFT_END>")
# Userinfo runs to the last @ before the path: a password may hold an un-escaped @.
URL_ORIGIN = re.compile(r"^[a-z][a-z0-9+.-]*://(?:[^/]*@)?([^/:@]+)(?::\d+)?/(.+)$", re.I)
SCP_ORIGIN = re.compile(r"^(?:[^@/]*@)?([^/:]+):(?!/)(.+)$")
# A scheme URL can hold spaces, so it runs to git's `: ` before the reason, or the line's end.
GIT_REMOTE_WORD = re.compile(r"\S*://.*?(?=: |$)|\S*@\S*")
# curl, ssh and git name the host bare in their reasons, configured or not.
GIT_HOST_REASON = re.compile(r"((?:resolve (?:host|proxy|hostname)|connect to(?: host)?|"
                             r"look up(?=\s+\S+ \(port)):?\s+)\S+", re.I)
# What follows is the server's own text.
GIT_SERVER_TEXT = re.compile(r"^(remote:|.*?remote error:).*", re.I)
REMOTE_HOST = re.compile(r"^[a-z][a-z0-9+.-]*://(?:[^/]*@)?(\[[^\]/]*\]|[^/:@]+)|"
                         r"^(?:[^@/]*@)?([^/:]{2,}):", re.I)
# The config keys whose values or names hold the URLs git may print a host of.
REMOTE_CONFIG = r"^(remote\..*\.(url|pushurl)|url\..*\.(insteadof|pushinsteadof))$"


# Never the URL itself: it can carry a user name and token.
NO_FOLDER = ("origin URL can't name a drafts folder: a path part is empty or only dots and "
             "spaces, holds '\\' or ':', or it holds an @ that can't be placed")


def _origin_parts(url: str) -> list[str] | None:
    match = URL_ORIGIN.match(url) or SCP_ORIGIN.match(url)
    if not match:
        return None
    # Any @ left after the user info the pattern took may be more of it (a password or token
    # holding `@`, `/`, `?` or `#`), and a real path's @ can't be told apart: refused before
    # anything is cut, since the folder name is printed.
    if "@" in match[1] + match[2]:
        raise ValueError(NO_FOLDER)
    path = match[2]
    if url.lower().startswith(("http://", "https://")):
        # A query or fragment can carry a token and never names the repo; in SCP and ssh
        # paths `?` and `#` are ordinary file-name characters.
        path = re.split(r"[?#]", path, maxsplit=1)[0]
    path = path.rstrip("/").removesuffix(".git")
    parts = [match[1], *path.split("/")]
    # Windows reads `\` as a separator, `D:` as a drive or stream, and trims trailing dots and
    # spaces (`.. ` is `..`): refused everywhere, so an origin names one folder on every OS.
    if any("\\" in part or ":" in part or not part.strip(". ") for part in parts):
        raise ValueError(NO_FOLDER)
    return parts


def drafts_dir(repo: str) -> Path:
    """The repo's drafts folder, outside the repo so hunting leaves nothing in it."""
    result = subprocess.run(
        ["git", "-C", repo, "remote", "get-url", "origin"],
        capture_output=True, text=True, encoding="utf-8",
    )
    parts = _origin_parts(result.stdout.strip()) if result.returncode == 0 else None
    # A repo with no origin names its folder from its own name, @ and all.
    if parts is None:
        parts = ["local", Path(repo).resolve().name]
    # One folder level per URL part, so acme-web/api and acme/web-api never share a folder;
    # a repo named "." or ".." would climb out of ~/.bug-hunter (origin parts are checked above).
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(NO_FOLDER)
    return Path.home().joinpath(".bug-hunter", *parts, "drafts")


def _git_error(stderr: str, remotes: str) -> str:
    """git's first `fatal:` or `error:` line, safe to print: remotes masked, controls escaped.

    `remotes` is `git config --get-regexp REMOTE_CONFIG`'s output for the repo git ran in.
    """
    lines = [line.strip() for line in stderr.splitlines() if line.strip()]
    # git's `fatal:` line says why it gave up; earlier `error:` and `ssh:` lines are curl's and
    # ssh's details, which name the host.
    line = next((line for prefix in ("fatal:", "error:") for line in lines
                 if line.startswith(prefix)),
                next((line for line in lines if not line.lower().startswith("remote:")),
                     "no message"))
    line = GIT_SERVER_TEXT.sub(r"\1 <server text>", line)
    # git hides a URL's user info but not a token in its query or path, and it quotes URLs and
    # paths alike. A quote inside the URL breaks pairing, so all from the first quote goes; the
    # text after the last one stays only when it follows a closing quote and isn't `: ` and
    # curl's or ssh's reason, which names the host again.
    start = min((i for i in (line.find("'"), line.find('"')) if i >= 0), default=-1)
    if start >= 0:
        rest = line[start + 1:]
        close = max(rest.rfind("'"), rest.rfind('"'))
        tail = rest[close + 1:]
        keep = tail if close >= 0 and tail[:1] in ("", " ") and ": " not in tail else ""
        line = f"{line[:start]}<remote>{keep}"
    line = GIT_REMOTE_WORD.sub("<remote>", line)
    line = GIT_HOST_REASON.sub(r"\1<remote>", line)
    # git prints a host bare in some errors (`unable to look up h (port 9418)`), and rewrites
    # URLs but not their hosts, so the configured remotes' hosts are masked wherever they are.
    hosts = set()
    for word in remotes.split():
        word = word.removeprefix("url.").removesuffix(".insteadof").removesuffix(
            ".pushinsteadof")
        if match := REMOTE_HOST.match(word):
            host = (match[1] or match[2]).strip("[]")
            hosts |= {host, unquote(host)}  # git prints the host decoded
    # An empty or one-letter host would mask every letter and leave nothing readable.
    hosts = {host for host in hosts if len(host) > 1}
    for host in sorted(hosts, key=len, reverse=True):
        line = re.sub(re.escape(host), "<remote>", line, flags=re.I)
    line = "".join(c if c.isprintable() else f"\\u{ord(c):04x}" for c in line)
    return line[:300]


def numbered(directory: Path) -> list[tuple[int, Path]]:
    """The `NN.md` drafts in a folder, in numeric order; other files are ignored."""
    if not directory.is_dir():
        return []
    found = [(int(m[1]), p) for p in directory.iterdir() if (m := DRAFT_NAME.match(p.name))]
    return sorted(found)


def title(path: Path) -> str | None:
    """A draft's `# ` title, or None when it has none."""
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.strip():
            return (line[2:].strip() or None) if line.startswith("# ") else None
    return None


FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")


def fenced(lines: list[str]):
    """Each line with whether it is part of a code block (its fence lines included)."""
    # CommonMark's rules: a Python traceback's indented `~~~~^^^^` caret line is plain text.
    opener = None
    for line in lines:
        match = FENCE.match(line)
        if opener is None:
            if match and not (match[1][0] == "`" and "`" in match[2]):
                opener = match[1]
            yield line, opener is not None
        else:
            if (match and match[1][0] == opener[0] and len(match[1]) >= len(opener)
                    and not match[2].strip()):
                opener = None
            yield line, True


def problems(text: str) -> list[str]:
    """Every way a draft breaks the fixed format; empty when it's good."""
    lines = text.splitlines()
    found = []
    first = next((line for line in lines if line.strip()), "")
    if not first.startswith("# "):
        found.append("missing a '# ' title line")
    elif not first[2:].strip():
        found.append("empty title after '# '")

    bodies = sections(text)
    order = [s for s in bodies if s in {r.casefold() for r in SECTIONS}]
    for section in SECTIONS:
        key = section.casefold()
        if key not in bodies:
            found.append(f"missing section: ## {section}")
        elif not any(line.strip() for line in bodies[key]):
            found.append(f"empty section: ## {section}")
    if order != [s.casefold() for s in SECTIONS if s.casefold() in bodies]:
        found.append("sections out of order: want " + " · ".join(SECTIONS))

    steps = bodies.get("steps to reproduce", [])
    if steps and not any(in_fence for _, in_fence in fenced(steps)):
        found.append("## Steps to reproduce has no code block with the actual output")
    # A browser draft writes its test with a heredoc the verifier's shell runs: a second end
    # line inside the test would end it early and run the rest as commands.
    if any("<<'BH_TEST_END'" in line for line in steps) and \
            sum(line.strip() == "BH_TEST_END" for line in steps) != 1:
        found.append("## Steps to reproduce: the test's heredoc needs exactly one BH_TEST_END "
                     "line, its last")
    # The hunter writes a finding-v1 draft through a heredoc ending at its run's delimiter:
    # one inside the draft would end it early and run the rest as commands.
    if any(DRAFT_END.fullmatch(line.strip()) for line in lines):
        found.append("a line equal to BH_DRAFT_END would end the hunter's heredoc early; "
                     "reword it")
    return found


def _home_problems(text: str) -> list[str]:
    """The owner's home folder in a draft: it names their account in a public issue."""
    home = Path.home().as_posix().rstrip("/").lower()
    forms = {home, home.replace("/", "\\"), home.replace("/", "\\\\")}
    if home[1:2] == ":":
        forms.add("/" + home[0] + home[2:])  # Git Bash: C:/Users/x -> /c/Users/x
    lowered = text.lower()
    if len(home) > 3 and any(form in lowered for form in forms):
        return ["contains your home folder's path, which names your account"]
    return []


def _live_problems(text: str, targets: list[tuple[dict, str]], replay: bool = False) -> list[str]:
    """Ways a live draft would leak a target's host or a login into a public issue."""
    found = []
    setup = next((line for line in text.splitlines()
                  if line.strip().lower().startswith("set before running:")), None)
    for (_, variable), leaked in zip(targets, every_leak(text, targets, replay), strict=True):
        found += leaked
        if setup is None or not re.search(rf"\b{variable}\b", setup):
            found.append(f"missing a 'Set before running:' line naming {variable}")
    return found


def leaks(text: str, target: dict, variable: str = "BASE", replay: bool = False) -> list[str]:
    """The target's host, the proxy's account header or a login in `text`, never echoed."""
    return every_leak(text, [(target, variable)], replay)[0]


def every_leak(text: str, targets: Sequence[tuple[dict, str]],
               replay: bool = False) -> list[list[str]]:
    """`leaks` for each (target, its variable), in order, decoding `text` once for all."""
    # An HTTP-replay draft (a reference run) logs in through ACCEPT_ACCOUNT_<NAME>, not curl.
    def login(name: str) -> str:
        return f"ACCEPT_ACCOUNT_{name}" if replay else f'-H "${name}_AUTH"'
    from live_proxy import LOCAL_HOSTS  # live_proxy imports this module

    if not targets:
        return []
    every = []
    # Every check runs on every decoded spelling, so no encoding layer hides a value.
    decoded = _spellings(text)
    header = any("x-bug-hunter-account" in t.lower() for t in decoded)
    # Decoded only for an account with a word-shaped login, the only kind it checks.
    setup: list[set[str] | None] = []
    for target, variable in targets:
        found = []
        every.append(found)
        patterns = _host_patterns(urlsplit(target["url"]), LOCAL_HOSTS)
        if any(re.search(p, t, re.I) for p in patterns for t in decoded):
            whose = "target's" if variable == "BASE" else "reference's"
            found.append(f"names the {whose} host: write \"${variable}\" instead")
        if header:
            found.append(f"writes the proxy's account header: write {login('<ACCOUNT>')} instead")
            header = False
        # The placeholders drafts are told to write, of every account, exactly as written
        # ($ADMIN7_AUTH, ACCEPT_ACCOUNT_ADMIN7): one whose login is another account's name, or
        # its own upper-cased, must not make them a login. Case-sensitive and with the `$`, so
        # a field or cookie named like one (user_auth=…, USER_AUTH=…) keeps the context of its
        # value; `${NAME_AUTH` only when closed, so a default (${NAME_AUTH:-value}) keeps it too.
        # A closed one with no value to give (${NAME_AUTH:?}, ${NAME_AUTH#Bearer }) holds none.
        # The one `Set before running:` line names them bare, as drafts are told to: only that
        # form, backticked or not and followed by its description, a comma or the line end
        # (`BOB_AUTH` (a header …)), so a name written any other way (**BOB_AUTH**=…,
        # BOB_AUTH is …) is a field there as anywhere. There it is read as PASSWORD: still a
        # credential field before a value, but no longer holding its account's name, which may
        # be that account's login in any case (OPS42X_AUTH for Bearer OPS42X).
        spellings = decoded
        names = "|".join(re.escape(n.upper()) for n in target["accounts"])
        if names:
            def closed(name: str, headers: dict) -> str:
                # Only a scheme word of this account's own headers (Bearer, ApiKey): never
                # a cookie pair or another account's value, which would hide what follows.
                schemes = "|".join(re.escape(w) for w in {v.split()[0] for v in headers.values()
                                                          if len(v.split()) > 1}
                                   if re.fullmatch(r"[A-Za-z][A-Za-z0-9-]{0,31}", w))
                strip = rf"|#{{1,2}}(?i:{schemes})[ *]?" if schemes else ""
                return rf"{re.escape(name.upper())}_AUTH(?::?[-=?+]{strip})?"
            closed_forms = "|".join(closed(n, h) for n, h in target["accounts"].items())
            placeholder = re.compile(rf"\$(?:\{{(?:{closed_forms})\}}"
                                     rf"|(?:{names})_AUTH(?![\w-]))"
                                     rf"|(?<![\w-])ACCEPT_ACCOUNT_(?:{names})(?![\w-])")
            bare = re.compile(rf"(?:(?<!`)`(?:{names})_AUTH`(?!`)"
                              rf"|(?<![\w`$-])(?:{names})_AUTH(?![\w`-]))"
                              rf"(?=[^\S\n]*+(?:\(|,|\n|$))")
            field = re.compile(rf"(?<![\w-])(?:{names})_AUTH(?![\w-])")
            spellings = {_setup_blanked(placeholder.sub(" ", t), bare, field) for t in decoded}
        for name, headers in target["accounts"].items():
            words = _setup_words(headers, target["url"], target["accounts"])
            if words and not setup:
                setup.append(_setup_lines(text, decoded))
            if any(_holds_login(t, headers, target["url"]) for t in spellings) or \
                    (words and _setup_holds_word(setup[0], words)):
                found.append(f"holds a login value of account {name}: "
                             f"write {login(name.upper())} instead")
    return every


def _setup_blanked(text: str, name: re.Pattern, field: re.Pattern) -> str:
    """`text` with `name` blanked, then `field` read as PASSWORD, on its `Set before running:`
    line, found as _live_problems finds it: the first one, split where str.splitlines splits."""
    lines = text.splitlines(keepends=True)
    i = _setup_index(lines)
    if i is None:
        return text
    line = lines[i]
    # A name ending its line is still a field when the next line gives it a value
    # (`BOB_AUTH`, then ": …" as a definition list).
    valued = i + 1 < len(lines) and VALUE_NEXT.match(lines[i + 1]) is not None
    line = name.sub(lambda m: m[0] if valued and not line[m.end():].strip() else " ", line)
    lines[i] = field.sub("PASSWORD", line)
    return "".join(lines)


def _setup_index(lines: list[str]) -> int | None:
    return next((i for i, line in enumerate(lines)
                 if line.strip().lower().startswith("set before running:")), None)


def _setup_words(headers: dict, url: str, accounts: Iterable[str]) -> set[str]:
    """The word-shaped logins of these headers that the `Set before running:` line may never
    hold: its names are blanked there, so no field stands before a value in its description
    (`MEMBER_AUTH` (sunflower))."""
    _, _, words, plain = _login_words(headers, url)
    # The description names the account (logs in as member), so a login equal to an
    # account's name can't be told from it.
    return {w for w in words - plain if w.lower() not in {a.lower() for a in accounts}}


def _setup_lines(text: str, decoded: Iterable[str]) -> set[str] | None:
    """Every spelling of the `Set before running:` line, as `text` or any decoding of it
    shows it, with line breaks read as spaces, so an escaped break glued to a value
    (x\\nsunflower) neither hides it nor moves it off that line; None past the bound."""
    lines = {lines[i] for lines in map(str.splitlines, [text, *decoded])
             if (i := _setup_index(lines)) is not None}
    found: set[str] = set()
    for line in lines:
        found |= {re.sub(r"\s", " ", s) for s in _spellings(line)}
        if len(found) > 4 * MAX_SPELLINGS:
            return None
    return found


def _setup_holds_word(lines: set[str] | None, words: set[str]) -> bool:
    """Whether a spelling of the Set line holds one of `words`; one past the bound always."""
    if lines is None:
        return True
    # ASCII edges: a letter of another script beside a value must never hide it.
    pattern = re.compile(rf"(?<!{WORD}|-)(?i:{'|'.join(map(re.escape, words))})(?!{WORD}|-)")
    return any(pattern.search(line) for line in lines)


VALUE_NEXT = re.compile(r"[^\S\n]*+[^\w\s:=]{0,8}+[:=]")


# A login piece shaped like a word ("member", "admin1"): prose is full of these, so one only
# counts next to what makes it a credential. Long letter runs are random tokens, not words.
WORDLIKE = re.compile(r"[A-Z]?[a-z]+\d{0,3}")  # lower or Capitalized: mixed case is random
WORDLIKE_MAX = 15
# Letter pairs that are rare in English words (under 1 in 10,000 pairs of /usr/share/dict/words):
# a lowercase run holding one (qwxzkvbnmt) is a random token, not a word, so it counts anywhere.
RARE_PAIRS = frozenset("""
aa aj aq bf bg bh bj bk bm bn bp bq bv bw bx bz cb cd cf cg cj cm cn cp cq cv cw cx cz db
dc dj dk dp dq dt dx dz fb fc fd fg fh fj fk fm fn fp fq fs fv fw fx fz gb gc gd gf gj gk
gp gq gt gv gw gx gz hb hc hd hg hh hj hk hp hq hs hv hx hz ii ij iw iy jb jc jd jf jg jh
ji jj jk jl jm jn jp jq jr js jt jv jw jx jy jz kb kc kd kf kg kj kk km kp kq kr kt kv kx
kz lh lj lq lr lx lz mc md mf mg mh mj mk mq mr mt mv mw mx mz nx oj pb pc pd pf pg pj pk
pm pq pv pw px pz qa qb qc qd qe qf qg qh qi qj qk ql qm qn qo qp qq qr qs qt qv qw qx qy
qz rj rq rx rz sd sg sj sr sv sx sz td tg tj tk tq tv tx tz uh uj uq uu uw uy uz vb vc vd
vf vg vh vj vk vl vm vn vp vq vr vs vt vv vw vx vy vz wb wc wd wf wg wj wk wm wp wq wt wu
wv ww wx wy wz xb xd xf xg xh xj xk xl xm xn xq xr xs xu xv xw xx xz yf yh yj yk yq yu yv
yx yy yz zb zc zd zf zg zh zj zk zl zm zn zp zq zr zs zt zu zv zw zx
""".split())
CREDENTIAL_FIELDS = r"password|passwd|pwd|pass|token|secret|api[_-]?key|key|auth"
# In prose ("the password is …") only names that mean a credential: "key is" and "auth is" are
# ordinary sentences.
PROSE_FIELDS = r"password|passwd|pwd|token|secret|api[_-]?key"
SESSION_LIKE = re.compile(r"sess|sid|auth|tok|jwt|csrf|xsrf|login|remember|key|secret|pass"
                          r"|cred|bearer|access|refresh|user|account|identity|id\s*$", re.I)
PROSE_TWO_WORDS = r"(?<![\w-])(?i:api|secret|access)\s++(?i:key|token)(?![\w-])"
# Where a name starts or ends inside an identifier: its edge, `_`/`-`, or a camelCase hump.
SEGMENT_START = r"(?:(?<![\w-])|(?<=[_-])|(?<=[a-z0-9])(?=[A-Z]))"
SEGMENT_END = r"(?=[_-]|(?<=[a-z0-9])[A-Z]|[^\w-]|\Z)"


def _login_words(headers: dict, url: str) -> tuple[set[str], set[str], set[str], set[str]]:
    """These headers' login pieces; those of letters alone; those that read as words; and the
    word values of cookies that aren't session or auth cookies."""
    from live_proxy import _cookies, _pieces  # live_proxy imports this module

    # Every form the proxy masks: as sent, JSON-escaped, percent-encoded, HTML entities and a
    # Basic login decoded; forms under 6 characters would match ordinary words.
    pieces = _pieces({"url": url, "accounts": {"_": headers}})
    # A word-shaped value of a cookie that isn't a session or auth cookie (device=desktop)
    # holds no secret on its own: it counts only as a credential, like a word login.
    cookies = [c for h, v in headers.items() if h.lower() == "cookie" for c in _cookies(v)]
    # Word-shaped: up to one rare pair (desktop's "kt"), where a random value has several.
    plain = {v for n, v in cookies if not SESSION_LIKE.search(n) and WORDLIKE.fullmatch(v)
             and len(v) <= WORDLIKE_MAX and _rare_pairs(v) <= 1}
    plain = {p for p in plain - _whole_values(headers) - {v for n, v in cookies
                                                          if SESSION_LIKE.search(n)}
             if len(p) >= 6}
    letters = {p for p in pieces - plain if WORDLIKE.fullmatch(p) and len(p) >= 6}
    words = {p for p in letters if len(p) <= WORDLIKE_MAX and _reads_as_word(p)} | plain
    return pieces, letters, words, plain


def _holds_login(text: str, headers: dict, url: str) -> bool:
    """Whether `text` holds one of these login headers' values, or a part one could echo."""
    from live_proxy import _cookies, _forms  # live_proxy imports this module

    pieces, letters, words, _ = _login_words(headers, url)
    # A random letters-only token counts anywhere and in any case, as a credential word does.
    lowered = text.lower()
    if any(p.lower() in lowered for p in letters - words):
        return True
    if any(len(form) >= 6 and form in text for p in pieces - words for form in _forms(p)):
        return True
    if not words:
        return False
    # A word counts only as a credential: after this account's auth scheme, or after any field
    # or flag with one of these headers' or cookies' names or a credential word as a whole
    # segment of its name (access_token, --password, X-Auth-Token, <newPassword>), so prose
    # ("Author: a member", "Bypass: member") stays clean.
    names = {h for h in headers} | {n for v in headers.values() for n, _ in _cookies(v)}
    context = "|".join([*(re.escape(n) for n in names if n), CREDENTIAL_FIELDS])
    schemes = {v.split()[0] for v in headers.values() if len(v.split()) > 1}
    scheme = rf"(?i:{'|'.join(map(re.escape, schemes))})\s++" if schemes else None
    # One start per identifier and possessive runs: drafts and echoed responses are untrusted,
    # and a backtracking field match is cubic on a long run like "authauth…".
    # Then punctuation before the value (`: "`, `>`, `=`, `": ["`), or only spaces after a flag.
    def named(fields: str) -> str:
        return (rf"(?<![\w-])"
                rf"(?=[\w-]*?{SEGMENT_START}(?i:{fields}){SEGMENT_END})[\w-]++")
    name = named(context)
    prose = named("|".join([*(re.escape(n) for n in names if n), PROSE_FIELDS]))
    # After the punctuation, one `value` key or element may stand between (name="password"
    # value="…", "name":"token","value":"…", <password><value>…), then at most one `[` and
    # one quote, so an empty value ("") is never crossed; in prose, "is" or "was" (the
    # password is: …, the token value was **…**), then anything but a sentence or line end.
    # Up to 32 other attributes or keys may stand beside that `value` (name="password"
    # type="text" value="…"); bounded, so a hostile run of them stays linear.
    # Never across an empty quoted value (password="" member): the value there is empty. A
    # pair beside another quote or before a word ("""…""", ''member'') isn't empty; one
    # JSON-escaped (\"\"), or escaped again for JSON in JSON (\\\"\\\"), is empty too.
    escaped = "|".join(re.escape(("\\" * depth + q) * 2) for depth in (1, 3, 7, 15)
                       for q in "\"'")
    empty = (r"""(?!(?<!["'])(?:""|'')(?![\w"'])"""
             rf"""|(?<![\\"'])(?:{escaped})(?![\w"'\\]))""")
    punct = rf"{empty}[^\w\s](?:{empty}\W)*+"
    attr = (r"(?:[\w-]++[\"']?\s*+[:=]\s*+(?:\"[^\"\n]{0,256}+\"|'[^'\n]{0,256}+'"
            r"|[^\s\"'<>=`,]{1,256}+)|[\w-]++(?=\s))"
            r"[\s,]*+[\"']?")
    # Unquoted HTML attributes too (name=password type=text value=…), after a space; a
    # boolean one (required) has no value.
    bare = (r"[\w-]++(?:\s*+=\s*+(?:\"[^\"\n]{0,256}+\"|'[^'\n]{0,256}+'"
            r"|[^\s\"'<>=`]{1,256}+))?\s++")
    # Markup between "is:" and the value: one HTML tag at a time (<code>, <br/>, <span x=y>,
    # a quoted attribute holding `>`), or a character that is no word, sentence or line end.
    # Its runs below give a tag back, so <member> is still the value; only a `<` can start
    # either, so that stays linear.
    tag = r"""(?:\s++(?:[^<>"'\n]|"[^"\n]{0,256}+"|'[^'\n]{0,256}+'){0,256}+)?"""
    gap = rf"(?:</?(?i:[a-z][a-z0-9]{{0,9}}+){tag}/?>|[^\w\n.!?;]|_)"
    # After "is:" and any markup (**, _), the value may start on the next line or after a blank
    # one, after a list number (1.) there or on the same line, or as a tag's value attribute
    # (<input value="…">), after the same markup, line breaks and list number. The tag's prefix
    # runs are bounded, so trying it before the other branch stays linear.
    number = r"[0-9]{1,3}+[.)](?=[^\S\n])"
    tag_value = r"<(?i:[a-z][a-z0-9]{0,9}+)\s[^<>\n]{0,256}?(?i:value)\s*+=\s*+[\"']?"
    tag_prefix = (rf"{gap}{{0,8}}(?:(?:\n[^\S\n]*+){{1,2}}+{gap}{{0,8}})?"
                  rf"(?:{number}{gap}{{0,8}})?")
    field = (rf"(?:{name}\s*+{punct}(?:(?:{attr}){{0,32}}(?i:value)[\"']?\s*+[:=>]"
             rf"\s*+(?:\[\s*+)?[\"']?)?|(?=-){name}\s++"
             rf"|{name}\s++(?:{bare}){{0,32}}(?i:value)\s*+=\s*+[\"']?"
             rf"|(?:{prose}|{PROSE_TWO_WORDS})\s++(?:(?i:value)\s++)?(?i:is|was)(?![\w-])"
             rf"(?:[^\S\n]*+[^\w\s.!?;:]*+:(?:{tag_prefix}{tag_value}"
             rf"|{gap}*(?:(?:\n[^\S\n]*+){{1,2}}+(?:{number})?|{number}))?)?{gap}*)"
             rf"{f'(?:{scheme})?' if scheme else ''}")
    before = f"(?:{field}|\\b{scheme})" if scheme else field
    word = "|".join(map(re.escape, words))
    if re.search(rf"{before}(?i:{word})(?![\w-])", text):
        return True
    # The `value` key first: value="…" name="password", {"value":"…","name":"token"}.
    return re.search(rf"(?<![\w-])(?i:value)[\"']?\s*+[:=]\s*+[\"']?(?i:{word})(?![\w-])"
                     rf"[\"']?[\s,]*+[\"']?(?:{attr}){{0,32}}(?i:name)[\"']?\s*+[:=]\s*+[\"']?"
                     rf"{name}", text) is not None


def _whole_values(headers: dict) -> set[str]:
    """Each header's value and its credential after the scheme, and Basic logins decoded."""
    from live_proxy import _basic_passwords  # live_proxy imports this module

    found = {p.strip() for v in headers.values() for p in (v, v.strip().partition(" ")[2])}
    for _, decoded in _basic_passwords([("", headers)]):
        found |= {decoded.strip(), decoded.partition(":")[2].strip()}
    return found


CUT_AT = re.compile(r"[\s\"'`<>]")


def cut_whole(text: str, limit: int) -> str:
    """`text` cut to at most `limit` characters before a space, quote or angle bracket."""
    # Hosts, URLs and tokens hold none of those, so one is kept whole or dropped, never left
    # as a prefix; a run with none of them before the limit is dropped whole.
    if len(text) <= limit:
        return text
    return text[:max((m.start() for m in CUT_AT.finditer(text, 0, limit + 1)), default=0)]


def _reads_as_word(piece: str) -> bool:
    return _rare_pairs(piece) == 0


def _rare_pairs(piece: str) -> int:
    letters = piece.rstrip("0123456789").lower()
    return sum(letters[i:i + 2] in RARE_PAIRS for i in range(len(letters) - 1))


def _spellings(text: str) -> set[str]:
    """`text` and what it decodes to (JSON escapes, HTML entities, %xx), to any depth."""
    found = frontier = {text}
    # Each decoding is applied again to what it gave until nothing new comes out; bounded,
    # since every round can triple the set.
    for _ in range(MAX_DECODE_ROUNDS):
        frontier = {d for t in frontier
                    for d in (unquote(t), html.unescape(t), _json_unescaped(t),
                              HEX_ESCAPE.sub(lambda m: chr(int(m[1], 16)), t),
                              ANSI.sub("", t))} - found
        if not frontier or len(found) > MAX_SPELLINGS:
            break
        found = found | frontier
    return found


def _json_unescaped(text: str) -> str:
    # One left-to-right pass, as a JSON parser reads a string: `\\n` is a backslash then n.
    return JSON_ESCAPE.sub(lambda m: chr(int(m[1][1:], 16)) if m[1][0] in "uU"
                           else JSON_LETTERS[m[1]], text)


DEFAULT_PORTS = {"http": 80, "ws": 80, "https": 443, "wss": 443}
# An IPv6 spelling ends where no longer address goes on: not before a letter, digit or `_`,
# nor before `:` and another group (2001:db8::1:5, std::vector); "2001:db8::1: timeout" counts.
# Right boundaries are ASCII and case-sensitive, so a letter of another script after a host
# (fd00::1失败), or one re.I folds into ASCII (K, ſ), never hides it.
WORD = "(?-i:[0-9A-Za-z_])"
V6_END = rf"(?!{WORD}|:(?:{WORD}|:))"
# Anything up to the bracket, bounded so a hostile run of "[::1%" stays linear.
ZONE = r"(?:%[^\]\s]{0,64}+)?"
# Where a host name ends with no port after it: not in a longer name or before a port.
HOST_END = r"(?!(?-i:[0-9A-Za-z_.-])|:[0-9])"
# An `@` escaped once (an HTML reference with or without `;`, a JSON or JS escape, %40) or
# twice, its escape's own `&`, `\` or `%` escaped again (&amp;#64;, \u0026#64;, %5Cu0040,
# &#92;u0040, %2540 at any depth): the leak scan decodes each of them. Not covered: deeper mixed
# layers, and a second layer that escapes the escape's other characters (%25%34%30, &&num;64;).
_AMP = r"(?:&(?:amp;?)*+|%(?:25)*+26|\\u0026|\\x26|&#0*38;?|&#x0*26;?)"
_BACKSLASH = r"(?:\\|%(?:25)*+5c|\\u005c|\\x5c|&#0*92;?|&#x0*5c;?|&bsol;)"
_PERCENT = r"(?:%(?:25)*+|\\u0025|\\x25|&#0*37;|&#x0*25;|&percnt;)"
AT = (rf"(?:{_AMP}(?:#0*64(?![0-9]);?|#x0*40(?![0-9a-f]);?|commat;)|{_BACKSLASH}(?:u0040|x40)"
      rf"|{_PERCENT}40)")
# What may follow a link's host or port: the text's end, whitespace, a path, query or fragment,
# a quote, bracket or markup, a JSON-escaped slash, quote, angle bracket or whitespace, sentence
# punctuation before any of those, or an `&` (a query an HTML page wrote without its `?`, an
# entity), which _link_pattern's userinfo look then reads through. An escape's letter is matched
# case-sensitively: JSON has no \U, \N or \T, and in JS they are just the letter.
_ESCAPED_END = r"""\\(?-i:[/"nrt]|u00(?:22|3[cCeE]))"""
_ENDS = rf"""\Z|[\s/?#"'<>`)\]}},&|*]|{_ESCAPED_END}"""
LINK_END = rf"(?={_ENDS}|[.,;:!](?:{_ENDS}))"
# Where a short IPv4 form (127.1, 0.0.0.0) may start: not inside a longer address
# (192.168.127.1, 10.0.0.0.0), but after an escape that ends in a digit, which the masker sees
# undecoded. Escapes are covered by kind: a backslash and 1 to 6 hex digits (CSS, and JS octal
# \40), \x, \u, \U, %u, %xx and quoted-printable =xx. Every %25 layer after the first ends in
# 2525xx, so two lookbehinds reach any %25 depth. Escapes mixed across layers are not covered.
# Escapes of one length share a lookbehind, so few run at each digit.
SHORT_START = (r"(?:(?<![0-9.])|(?<=\\[0-9a-f])|(?<=[%=\\][0-9a-f]{2})|(?<=\\[0-9a-fx][0-9a-f]{2})"
               r"|(?<=\\[0-9a-f]{4})|(?<=\\[0-9a-fu][0-9a-f]{4})|(?<=%u[0-9a-f]{4})"
               r"|(?<=\\[0-9a-f]{6})|(?<=%25[0-9a-f]{2})|(?<=2525[0-9a-f]{2})"
               r"|(?<=\\U[0-9a-f]{8}))")
# A short form of 0.0.0.0 (0, 0.0, 0.0.0) starts as SHORT_START allows, but never right after
# an ASCII letter, a bracket, a brace, a parenthesis or a comma: there it is ordinary text
# (items[0:5000], {0:5000}, buf[0:80]), not a host. Escapes still reach it, a one-letter one
# (\n) too, which the leak scan decodes, as do an HTML entity without its `;` (&amp) and a
# terminal code ([1m, [38;5;196m, its ESC written any way) with up to 16 parameter
# characters; longer codes are not covered. The letters are matched without re.I, which would
# fold the Kelvin sign, long s and dotted or dotless i into them.
_PLAIN_START = r"(?:(?<![0-9.])"
assert SHORT_START.startswith(_PLAIN_START)
ZERO_START = (r"(?:(?<![0-9.\[{(,])(?<!(?-i:[A-Za-z]))|(?<=\\[a-z])"
              + "".join(rf"|(?<=&[a-z]{{{n}}})" for n in range(2, 7))
              + "".join(rf"|(?<=\[[0-9;]{{{n}}}[@-~])" for n in range(17))
              + SHORT_START.removeprefix(_PLAIN_START))
# The addresses a loopback target is reached at besides "localhost" and 127.0.0.0/8 (one
# pattern, below): 0.0.0.0 and :: reach the same server.
LOOPBACK = tuple(map(ipaddress.ip_address, ("0.0.0.0", "::1", "::")))


def _host(url) -> str:
    # DNS reads uat.acme.test. as uat.acme.test.
    return (url.hostname or "").lower().rstrip(".")


def _local(host: str, local_hosts: set[str]) -> bool:
    """Whether `host` is the machine itself, in any spelling the leak scan reads as loopback."""
    # The one source of loopback spellings, so short, octal and mapped forms (127.1, 0177.0.0.1,
    # ::ffff:127.0.0.1), which ipaddress rejects or doesn't call loopback, count too. A dotted
    # IPv4 host is read as the OS connects to it too: 0127.0.0.1 is octal, 87.0.0.1. Both must
    # agree, so a spelling the patterns don't cover (2130706433) stays a plain name, masked as
    # written.
    spelled = host in local_hosts or re.fullmatch(_loopback(), host, re.I) is not None
    if spelled and re.fullmatch(r"[0-9.]++", host):
        try:
            packed = socket.inet_aton(host)
        except OSError:
            return False
        return packed[0] == 127 or packed == bytes(4)
    return spelled


def _address(host: str):
    try:  # a zone (fe80::1%25eth0) names an interface, not another address
        return ipaddress.ip_address(host.partition("%")[0])
    except ValueError:
        return None


def _octets(address) -> str:
    # Zero-padded octets too (10.0.0.01).
    return r"\.".join(f"0*{octet}" for octet in address.packed)


def _ip_spellings(address) -> list[tuple[str, str]]:
    """Every way to write an IP address, each with where it ends when no port follows: IPv4
    zero-padded and as an IPv4-mapped IPv6 address; IPv6 in any spelling, bracketed (with a
    zone) or not, and each spelling no longer address can follow with any port after it."""
    if address.version == 4:
        # A leading 0* starts only at a run's first zero, so a long run of zeros stays linear.
        # 0.0.0.0 needs SHORT_START, or it matches inside 10.0.0.0.0.
        guard = SHORT_START if address.packed == bytes(4) else "(?<!0)"
        found = [(guard + _octets(address), "(?![0-9])")]
        return found + _ip_spellings(ipaddress.IPv6Address(f"::ffff:{address}"))
    tree = _ipv6_pattern(address)
    # A spelling no longer address can follow (_ipv6_pattern's `closed`) followed by ":" and a
    # digit is the address and a port, whatever the port (2001:db8:0:0:0:0:0:1:8080).
    return [(rf"\[{tree}{ZONE}\]", ""), (tree, V6_END),
            (_ipv6_pattern(address, closed=True), "(?=:[0-9])")]


def _loopback_net() -> list[str]:
    """Every spelling of any 127.0.0.0/8 address: dotted, padded or short (127.1, 127.0.1), and
    IPv4-mapped IPv6, dotted or hex (::ffff:7f00:2), bracketed with a zone or not."""
    # The whole form needs only a zero guard, like any IPv4 target; the short forms need
    # SHORT_START. Possessive digit runs stay linear. A leading octet may be octal (0177), and
    # 0.0.0.0 may be short (0, 0.0), as WHATWG, inet_aton and curl read them.
    first = r"(?:0*+127|0++177)"
    # SHORT_START for 127's short forms and 0.0.0.0 whole, ZERO_START for 0.0.0.0's short
    # forms, behind a one-character gate, so their lookbehinds run only where a short form can
    # start, and inside a run of digits their first lookbehind fails at once.
    short = (rf"(?=[01])(?:{SHORT_START}(?:{first}(?:\.[0-9]++){{1,2}}|0++(?:\.0++){{3}})"
             rf"|{ZERO_START}0++(?:\.0++){{0,2}})")
    dotted = [rf"(?<!0){first}(?:\.[0-9]++){{3}}", short]
    mapped = _ipv6_pattern(ipaddress.IPv6Address("::ffff:127.0.0.1"),
                           r"7f[0-9a-f]{2}", "[0-9a-f]{1,4}",
                           r"0*+127\.[0-9]++\.[0-9]++\.[0-9]++")
    return dotted + [rf"\[{mapped}{ZONE}\]", mapped]


def _loopback() -> str:
    """Every spelling of a loopback host: localhost and each loopback address's IP spellings."""
    # 0.0.0.0's dotted spelling (an IPv4 address's first) is _loopback_net's short form.
    spellings = _loopback_net() + [s for a in LOOPBACK
                                   for s, _ in _ip_spellings(a)[a.version == 4:]]
    # The lookahead fails at once where no spelling can start.
    return rf"(?=[l0-9\[:])(?:localhost\.?|{'|'.join(spellings)})"


def _port(port: int) -> str:
    # A URL parser reads :05000 as 5000.
    return rf":0*+{port}(?![0-9])"


def _ip(address, port: int | None) -> list[str]:
    """Every spelling of an IP target alone, and each with `port` after it (2001:db8::1:443)."""
    # With the port first: the masker takes the first spelling that matches, and a spelling no
    # longer address can follow would otherwise stop before the target's own port.
    return ([s + _port(port) for s, _ in _ip_spellings(address)] if port else []) + \
        [s + end for s, end in _ip_spellings(address)]


def _host_patterns(url, local_hosts: set[str]) -> list[str]:
    """Where `url`'s host names the target: one source for the leak scan and the masker."""
    # No left boundary anywhere: whatever stands before a host (an undecoded escape, `_`, a
    # letter of another script) must never hide it; over-refusing and over-masking are the
    # safe side. A right boundary only after a digit, so a longer port or address (the
    # proxy's own listener at 127.0.0.1:50003, 10.0.0.12) isn't the target.
    host, port = _host(url), url.port
    effective = port or DEFAULT_PORTS.get(url.scheme)
    # A URL's host position, with any user@ (its `@` may be escaped, as AT says, and the run
    # stops at a space or `/`, so it stays linear); the slashes may be JSON-escaped. The scheme run
    # is matched whole from its start and its end checked, so a long run stays linear and
    # scheme characters glued before it (git+http://, ...http://, -http://, an undecoded \057)
    # never hide the URL.
    def at(ends: str = "") -> str:
        return rf"(?<![a-z0-9+.-])[a-z0-9+.-]++{ends}:(?:\\?/){{2}}(?:[^\s/@]*?(?:@|{AT}))?"
    scheme = at()
    if _local(host, local_hosts):
        # Any loopback spelling with exactly the target's port, the scheme's default when the
        # URL names none; a bare "localhost" gives nothing away.
        alias = _loopback()
        if effective is None:
            return [rf"{scheme}{alias}{HOST_END}"]
        # A URL leaves out its own scheme's default port, whatever the target's scheme is.
        found = [rf"{alias}{_port(effective)}"]
        # Whatever is glued before the scheme (an undecoded \n, %0A, git+): only news:// and
        # snews://, which end in "ws", aren't ws://.
        prefix = {80: at("(?:(?<=http)|(?<=ws)(?<!news))"),
                  443: at("(?:(?<=https)|(?<=wss))")}.get(effective)
        if prefix:
            found.append(rf"{prefix}{alias}{HOST_END}")
        return found
    address = _address(host)
    if address:
        found = _ip(address, effective)
        if address.version == 6 and address.ipv4_mapped:
            port = f":{url.port}" if url.port else ""
            found += _host_patterns(urlsplit(f"{url.scheme}://{address.ipv4_mapped}{port}"),
                                    local_hosts)
        return found
    if "." in host or ":" in host:  # a domain: anywhere, subdomains included
        tail = r"(?![0-9a-f])" if ":" in host else r"(?![0-9])" if host[-1].isdigit() else ""
        return [re.escape(host) + tail]
    # A plain name ("ref") only after a scheme (and any user@) or with its port: elsewhere
    # every draft's own words ($REF_BASE, "reference", a /ref or //ref path, an @ref
    # decorator, qa@ref.com) would match. Known limit: the scan misses a protocol-relative //ref;
    # the masker routes it or hides it (_relative_name).
    name = re.escape(host) + r"\.?"
    found = [rf"{scheme}{name}(?!(?-i:[0-9A-Za-z_-])|\.{WORD})"]
    if port:
        found.append(rf"{name}{_port(port)}")
    return found


def _link_pattern(url, local_hosts: set[str]) -> str:
    """A link to `url`'s origin: its scheme, any spelling of its host, then its port (or none
    for the scheme's default), never where the host name goes on (uat.acme.test.evil)."""
    host = _host(url)
    address = _address(host)
    if _local(host, local_hosts):
        spelled = _loopback()
    elif address:
        spelled = f"(?:{'|'.join(s for s, _ in _ip_spellings(address))})"
    else:
        spelled = re.escape(host) + r"\.?"
    default = DEFAULT_PORTS.get(url.scheme)
    port = url.port if url.port != default else None
    if port:
        tail = _port(port)
    else:
        tail = (rf"(?:{_port(default)})?" if default else "") + HOST_END
    # Not before a non-ASCII character (http://localhost失), case-sensitively so re.I can't
    # fold K or ſ into ASCII: that is no link the listener serves, so the host is masked
    # instead. Not where userinfo follows, plain, as an entity or a JSON escape: in
    # http://uat.acme.test;@evil.test/ the host is evil.test. Other entities (&amp;) are
    # stepped over whole, and so is any whitespace but a space (a tab, LF, \v, U+00A0), which
    # some URL parser drops or keeps in the authority; the look stops only where a URL's
    # authority ends (a space, /, ?, #, a double quote, <, >, a backtick), so a
    # later address in the text (admin@acme.test) doesn't count; possessive, so linear.
    # The slashes may be JSON-escaped (http:\/\/), and the scheme left out (//host, as HTML
    # writes it) where nothing a scheme or a path is made of stands before them. Only what ends
    # the authority may follow (LINK_END): any other character there, an escape in any spelling
    # (\u003b@, ;\x40, %5C, &#92;) included, may decode to userinfo or a longer host, so the
    # host is masked instead. Past it, up to where the authority ends, any `%` or backslash
    # escape but whitespace is read as one that may decode to `@` (%25%34%30, \u003b@), so the
    # link is masked then too.
    return (rf"(?:(?<![a-z0-9+.-]){re.escape(url.scheme)}:|(?<![\w:/\\.+-]))(?:\\?/){{2}}"
            rf"{spelled}{tail}"
            rf"{LINK_END}(?!(?-i:[^\x00-\x7f]))"
            rf"(?!(?:[^ /?#@\"<>`\\&%]|\\(?-i:[nrt])|(?!{AT})&#?[0-9a-z]*+;?)*+"
            rf"(?:@|{AT}|%|(?!{_ESCAPED_END})\\))")


def _relative_name(url, local_hosts: set[str]) -> str | None:
    """A protocol-relative link (//ref) to `url`'s host when it is a plain name, else None."""
    # The masker's fallback for such a link it doesn't route: the host patterns find a plain
    # name only after a scheme or with its port.
    host = _host(url)
    if _local(host, local_hosts) or _address(host) or "." in host or ":" in host:
        return None
    # Each slash form _link_pattern's (?:\\?/){2} accepts, as fixed-width lookbehinds.
    return ("(?:" + "|".join(rf"(?<=(?<![\w:/\\.+-]){s})"
                             for s in ("//", r"\\/\\/", r"/\\/", r"\\//")) + ")"
            rf"{re.escape(host)}\.?(?!(?-i:[0-9A-Za-z_-])|\.{WORD})")


def _ipv6_pattern(address: ipaddress.IPv6Address, *last32: str, closed: bool = False) -> str:
    """Every way to write `address`: groups zero-padded or not, any run of zeros as `::`, and
    the last 32 bits as a dotted IPv4 tail. `last32`, when given, is three patterns that stand
    for those bits instead: the seventh group, the eighth, and the dotted tail. `closed` keeps
    only the spellings no longer address can follow: all eight groups, seven and a `::`, a
    trailing `::`, or the dotted tail."""
    groups: list = [int(address) >> (112 - 16 * i) & 0xFFFF for i in range(8)]
    if last32:
        groups[6:] = last32[:2]  # a pattern is never a zero group, so `::` never covers it

    def group(value) -> str:
        if isinstance(value, str):
            return f"(?:{value})"
        return "0{1,4}" if value == 0 else f"0{{0,{4 - len(f'{value:x}')}}}{value:x}"

    def atoms(part: list[int]) -> list[str]:
        return [a for i, v in enumerate(part) for a in ([":"] if i else []) + [group(v)]]

    def compressed(part: list[int]) -> list[list[str]]:
        found = [atoms(part)]
        for start in range(len(part)):
            for end in range(start + 1, len(part) + 1):
                if not any(part[start:end]):
                    found.append(atoms(part[:start]) + ["::"] + atoms(part[end:]))
        return found

    quad = f"(?:{last32[2]})" if last32 else \
        r"\.".join(f"0*{octet}" for octet in address.packed[12:])
    hexes = compressed(groups)
    if closed:  # eight groups written, seven and a `::` that can stand for only one, or a
        # trailing `::` (no address holds ":::")
        hexes = [s for s in hexes if s[-1] == "::"
                 or sum(a not in (":", "::") for a in s) + ("::" in s) == 8]
    spellings = hexes + [head + ([] if head[-1] == "::" else [":"]) + [quad]
                         for head in compressed(groups[:6])]
    # The spellings share their prefixes in one tree, so a hostile run of zeros and colons
    # walks one branch per position instead of trying each of about 100 spellings.
    tree: dict = {}
    for spelling in spellings:
        node = tree
        for atom in spelling:
            node = node.setdefault(atom, {})
        node[""] = {}

    def render(node: dict) -> str:
        branches = [atom + render(child) for atom, child in node.items() if atom]
        if "" in node:
            branches.append("")
        return branches[0] if len(branches) == 1 else "(?:" + "|".join(branches) + ")"

    # Every spelling starts with a zero, a `::` or the first group's first digit.
    return f"(?=[0:{groups[0]:x}])" + render(tree)


def heading(line: str) -> str:
    """A `## ` heading's name: casefolded, with a trailing `:` and the spaces around it dropped."""
    return line[3:].strip().rstrip(":").strip().casefold()


def sections(text: str) -> dict[str, list[str]]:
    """Each `## ` heading outside a fence (named by `heading`) and its lines."""
    bodies: dict[str, list[str]] = {}
    current = None
    for line, in_fence in fenced(text.splitlines()):
        if line.startswith("## ") and not in_fence:
            current = heading(line)
            bodies.setdefault(current, [])
        elif current is not None:
            bodies[current].append(line)
    return bodies


def expected_body(text: str) -> str:
    """The text of a draft's `## Expected` section."""
    return "\n".join(sections(text).get("expected", []))


def oracle_problems(text: str, spec: Path,
                    feature: str | None = None) -> tuple[list[str], list[str], list[str]]:
    """Ways a draft's Expected fails to rest on the spec (with `feature`, on that feature's
    criteria), and the criterion IDs and domain.md headings it cites."""
    from oracle import (  # oracle imports scope
        CRITERION,
        BadOracle,
        domain_headings,
        is_spec_gap,
        load_lock,
        rule_citations,
    )

    lock = load_lock(spec)
    known = {c["id"] for c in lock}
    body = expected_body(text)
    found = []
    ids = CRITERION.findall(body)
    if set(ids) - known:
        found.append("Expected cites a criterion that isn't in criteria.lock.json: "
                     + ", ".join(sorted(set(ids) - known)))
    if feature is not None and not any(c["feature"] == feature for c in lock):
        raise BadOracle("--feature names no feature of criteria.lock.json")
    if feature is not None:
        # The verifier is given only the part's own criteria, so another's can't be judged.
        others = set(ids) & known - {c["id"] for c in lock if c["feature"] == feature}
        if others:
            found.append(f"Expected cites a criterion of another feature than {feature}: "
                         + ", ".join(sorted(others)))
    rules, unknown = rule_citations(body, domain_headings(spec))
    if unknown:
        found.append("Expected cites a domain.md § that isn't a section of domain.md")
    if not is_spec_gap(text) and not (set(ids) & known or rules):
        found.append("Expected cites no criterion or domain.md rule (if none covers it, put "
                     "'Oracle: spec-gap' under the title)")
    return found, ids, rules


def _main(argv: list[str] | None = None) -> int:
    # Windows Python before 3.15 writes in the ANSI code page; the commands read UTF-8.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors=stream.errors)
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("dir", help="print the repo's drafts folder").add_argument("repo")
    sub.add_parser("next", help="print the next free draft number").add_argument("dir")
    sub.add_parser("delimiter", help="print a fresh end line for a hunter's draft heredoc")
    check = sub.add_parser("check", help="check a draft's format")
    check.add_argument("file")
    check.add_argument("--repo", help="with --target: the repo whose targets.json to read")
    check.add_argument("--target", help="a live draft: hide this target's host and logins")
    check.add_argument("--reference", help="also hide this reference's host and logins")
    check.add_argument("--oracle", type=Path, help="the spec folder Expected must cite")
    check.add_argument("--feature", help="with --oracle: the part's feature, whose criteria only")
    args = parser.parse_args(argv)
    if getattr(args, "reference", None) and not args.target:
        print("error: --reference needs --target", file=sys.stderr)
        return 1
    if getattr(args, "feature", None) is not None and not args.oracle:
        print("error: --feature needs --oracle", file=sys.stderr)
        return 1

    if args.command == "dir":
        try:
            print(drafts_dir(args.repo))
        except FileNotFoundError:
            print("error: git is not installed", file=sys.stderr)
            return 1
        except ValueError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        return 0
    if args.command == "delimiter":
        print(f"BH_DRAFT_END_{secrets.token_hex(8)}")
        return 0
    if args.command == "next":
        drafts = numbered(Path(args.dir))
        print(f"{(drafts[-1][0] if drafts else 0) + 1:02d}")
        return 0
    try:
        text = Path(args.file).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: cannot read {args.file}: {exc}", file=sys.stderr)
        return 1
    found = problems(text) + _home_problems(text)
    if args.oracle:
        from oracle import BadOracle

        try:
            found += oracle_problems(text, args.oracle, args.feature)[0]
        except BadOracle as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
    if args.target:
        from live_proxy import BadTarget, load_target  # live_proxy imports this module

        try:
            replay = bool(args.reference)
            targets = [(load_target(args.repo or ".", args.target), "BASE")]
            if args.reference:
                targets.append((load_target(args.repo or ".", args.reference), "REF_BASE"))
            found += _live_problems(text, targets, replay)
        except BadTarget as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
    for problem in dict.fromkeys(found):
        print(problem)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(_main())
