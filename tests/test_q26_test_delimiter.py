import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HUNTER = ROOT / "agents" / "bug-hunter.md"
HUNT = ROOT / "commands" / "hunt.md"


def section(text: str, heading: str) -> str:
    start = text.index(heading)
    end = text.find("\n## ", start + len(heading))
    return text[start:] if end == -1 else text[start:end]


def test_browser_hunter_ends_its_test_at_its_own_delimiter():
    browser = section(HUNTER.read_text(encoding="utf-8"), "## Browser")
    test_line = next(line for line in browser.splitlines() if "write `bh-repro.spec.ts`" in line)
    assert "<<'<TEST_END>'" in test_line, test_line
    assert "cat > bh-repro.spec.ts <<'BH_TEST_END'" not in test_line, test_line
    assert re.search(r"never (?:write|put|send) [^.]*TEST_END", browser, re.I), \
        "the hunter must keep its test delimiter out of requests, the test and the draft"
    assert re.search(r"no `TEST_END`[^.]*write no test[^.]*DROPPED", browser), browser


def test_hunt_gives_each_browser_hunter_a_delimiter():
    browser = section(HUNT.read_text(encoding="utf-8"), "## Browser mode")
    agents = next(line for line in browser.splitlines() if line.startswith("- **Agents"))
    assert "TEST_END" in agents, agents
    assert 'scripts/drafts.py" delimiter' in agents, agents


def test_hunt_saves_drafts_with_the_write_tool():
    hunt = HUNT.read_text(encoding="utf-8")
    step = next(line for line in hunt.splitlines() if line.startswith("4. Write each draft"))
    assert "Write tool" in step, step
    assert re.search(r"never [^.]*heredoc", step), step
