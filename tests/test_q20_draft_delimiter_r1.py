import re
from pathlib import Path

from conftest import run_script
from test_q3_replay_leftovers import rendered_draft
from test_reference import CREATE_AND_READ, http_draft

ROOT = Path(__file__).resolve().parent.parent


def test_a_placeholder_end_line_fails_the_check(tmp_path):
    good = http_draft(CREATE_AND_READ)
    draft = rendered_draft(
        tmp_path, good.replace("It crashes.", "It crashes.\n <DRAFT_END> \nrm -rf x"))
    result = run_script("drafts", "check", draft)
    assert result.returncode == 1, result.stdout
    assert "BH_DRAFT_END" in result.stdout, result.stdout


def test_a_hunter_without_its_delimiter_writes_no_draft():
    hunter = (ROOT / "agents" / "bug-hunter.md").read_text(encoding="utf-8")
    run_line = next(line for line in hunter.splitlines() if "<<'<DRAFT_END>'" in line)
    assert re.search(r"no `DRAFT_END`[^.]*write no draft[^.]*DROPPED", run_line), run_line
