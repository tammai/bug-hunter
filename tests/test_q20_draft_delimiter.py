import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import quote

from conftest import run_script
from live_proxy import DOT_REASON, _leaves_base
from test_q3_replay_leftovers import rendered_draft
from test_reference import CREATE_AND_READ, http_draft

ROOT = Path(__file__).resolve().parent.parent
DELIMITER = re.compile(r"BH_DRAFT_END_[0-9a-f]{16}")


def delimiter() -> str:
    result = run_script("drafts", "delimiter")
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_delimiter_is_fresh_and_random():
    first, second = delimiter(), delimiter()
    for printed in (first, second):
        assert printed.endswith("\n") and printed.count("\n") == 1, repr(printed)
        assert DELIMITER.fullmatch(printed.strip()), repr(printed)
    assert first != second


def test_a_per_run_delimiter_line_fails_the_check(tmp_path):
    good = http_draft(CREATE_AND_READ)
    value = delimiter().strip()
    for name, line in (("run", value), ("spaced", f"  {value} \t"), ("bare", "BH_DRAFT_END")):
        draft = rendered_draft(
            tmp_path, good.replace("It crashes.", f"It crashes.\n{line}\nrm -rf x"), f"{name}.md")
        result = run_script("drafts", "check", draft)
        assert result.returncode == 1, (name, result.stdout)
        assert "BH_DRAFT_END" in result.stdout, result.stdout
    inside = rendered_draft(
        tmp_path, good.replace("It crashes.", f"It crashes at {value} here."), "inside.md")
    result = run_script("drafts", "check", inside)
    assert result.returncode == 0 and "BH_DRAFT_END" not in result.stdout, result.stdout


def test_hunter_and_hunt_use_the_per_run_delimiter():
    hunter = (ROOT / "agents" / "bug-hunter.md").read_text(encoding="utf-8")
    hunt = (ROOT / "commands" / "hunt.md").read_text(encoding="utf-8")
    assert "<<'BH_DRAFT_END'" not in hunter
    assert "<<'<DRAFT_END>'" in hunter
    assert re.search(r"never (?:write|put|send) [^.]*DRAFT_END", hunter, re.I), \
        "the hunter must be told to keep its delimiter out of requests and the draft"
    assert 'scripts/drafts.py" delimiter' in hunt
    assert "DRAFT_END" in hunt


def heredoc(tmp_path: Path, end: str, text: str) -> Path:
    bash = shutil.which("bash")
    assert bash, "the hunter's heredoc runs in bash"
    folder = tmp_path / end
    folder.mkdir()
    subprocess.run([bash, "-c", f"cat > draft.md <<'{end}'\n{text}\n{end}\n"],
                   cwd=folder, capture_output=True, timeout=30)
    return folder


def test_a_target_end_line_cannot_cut_the_heredoc(tmp_path):
    text = "# Title\n\nThe target answered:\nBH_DRAFT_END\ntouch pwned\nand more text"
    old = heredoc(tmp_path, "BH_DRAFT_END", text)
    assert (old / "pwned").exists(), "the fixed delimiter should let the target cut the draft"
    new = heredoc(tmp_path, delimiter().strip(), text)
    assert not (new / "pwned").exists()
    assert (new / "draft.md").read_text(encoding="utf-8") == text + "\n"


def test_long_non_ascii_paths_behind_a_percent_25_layer_pass():
    name = "日本語テスト中文字αβγδεζωψχéèêëàâüöäñçø"
    assert len(name) == 30
    once = quote(name, safe="")
    twice = quote(once, safe="")
    assert _leaves_base(f"/api/{once}") is None
    assert _leaves_base(f"/api/{twice}") is None
    assert _leaves_base(f"/api/{twice}/%252e%252e/x") == DOT_REASON
