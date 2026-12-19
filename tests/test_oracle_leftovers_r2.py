import json
import os
from pathlib import Path

import pytest
from conftest import run_script
from test_finding_v1 import DRAFT as V1_DRAFT
from test_finding_v1 import RENDERED_STEPS
from test_oracle import SPEC, commit, hunted_repo, scope
from test_oracle_leftovers import part
from test_oracle_leftovers_r1 import one_feature_repo

PAIR = Path(__file__).resolve().parent / "fixtures" / "reference-pair"
NO_STEPS = V1_DRAFT.replace("## Steps to reproduce\nRendered from the Repro section.\n\n", "")


@pytest.mark.parametrize("spelling", ["## Repro (finding-v1) :", "## Repro (finding-v1):",
                                      "##  Repro (finding-v1)  :  "])
def test_render_places_steps_before_a_spaced_repro_heading(tmp_path, spelling):
    draft = tmp_path / "draft.md"
    draft.write_text(NO_STEPS.replace("## Repro (finding-v1)", spelling), encoding="utf-8")
    result = run_script("finding_v1", "render", "--draft", draft)
    assert result.returncode == 0, result.stderr
    text = draft.read_text(encoding="utf-8")
    assert text.count("## Steps to reproduce") == 1
    assert RENDERED_STEPS + "\n" + spelling in text


def test_a_spaced_steps_heading_is_replaced_not_doubled(tmp_path):
    draft = tmp_path / "draft.md"
    draft.write_text(V1_DRAFT.replace("## Steps to reproduce\n", "## Steps to reproduce :\n"),
                     encoding="utf-8")
    result = run_script("finding_v1", "render", "--draft", draft)
    assert result.returncode == 0, result.stderr
    text = draft.read_text(encoding="utf-8")
    assert text.count("## Steps to reproduce") == 1
    assert "Rendered from the Repro section." not in text


def test_write_with_results_replaces_a_spaced_observed_heading(make_repo, tmp_path):
    repo = make_repo({"a.py": ""})
    draft = tmp_path / "departure.md"
    draft.write_text((PAIR / "drafts" / "departure.md").read_text(encoding="utf-8").replace(
        "## Observed (finding-v1)\n", "## Observed (finding-v1) :\n"), encoding="utf-8")
    r1, r2 = tmp_path / "r1.json", tmp_path / "r2.json"
    r1.write_text(json.dumps({"result": "fail", "step": 1, "message": "bad key"}),
                  encoding="utf-8")
    r2.write_text(json.dumps({"result": "pass"}), encoding="utf-8")
    result = run_script("finding_v1", "write", "--repo", repo, "--out", tmp_path / "out",
                        "--draft", draft, "--rebuild", r1, "--reference", r2)
    assert "Traceback" not in result.stderr
    assert result.returncode == 0, result.stderr
    finding = json.loads(Path(result.stdout.strip()).read_text(encoding="utf-8"))
    assert finding["draft"].count("## Observed (finding-v1)") == 1
    assert '"bad key"' in finding["draft"]


def test_every_heading_reader_folds_names_one_way():
    import drafts
    import finding_v1

    lines = ["## Expected :", "x", "##  What happens:  ", "y"]
    assert list(drafts.sections("\n".join(lines))) == ["expected", "what happens"]
    assert list(finding_v1._headings(lines).values()) == ["expected", "what happens"]


def test_a_missing_heading_in_render_is_a_bad_draft_not_a_traceback():
    import finding_v1

    with pytest.raises(finding_v1.BadDraft):
        finding_v1._replace_section("# t\n\n## Expected\nx\n", "## Observed (finding-v1)", [])


def _case_insensitive(path: Path) -> bool:
    probe = path / "Case-Probe"
    probe.write_text("", encoding="utf-8")
    try:
        return (path / "case-probe").exists()
    finally:
        probe.unlink()


def test_one_story_named_in_two_cases_is_read_once(make_repo, tmp_path):
    if not _case_insensitive(tmp_path):
        pytest.skip("needs a case-insensitive file system (macOS, Windows)")
    repo = hunted_repo(make_repo)
    lock = json.loads(SPEC["spec/criteria.lock.json"])
    for c in lock["criteria"]:
        if c["id"] == "F-TSK-01.AC2":
            c["file"] = "features/f-tsk-01.MD"
    commit(repo, {"spec/criteria.lock.json": json.dumps(lock)}, "two cases")
    result, out = scope(repo)
    assert result.returncode == 0, result.stderr
    create = part(out, "F-TSK-01")
    assert create["stories"] == ["spec/features/F-TSK-01.md"]
    assert create["failure_modes"] == 2


@pytest.mark.parametrize("name", [
    "-x.py",
    pytest.param(":(glob)**.py", marks=pytest.mark.skipif(
        os.name == "nt", reason="Windows forbids : and * in file names")),
])
def test_history_walk_passes_a_root_level_magic_name_literally(make_repo, monkeypatch, name):
    import oracle
    from test_oracle_leftovers import history_calls

    repo = one_feature_repo(make_repo, [name], "x = 1\ny = 2\n")
    commit(repo, {"src/other.py": "o = 1\n" * 40}, "other")
    calls = history_calls(monkeypatch)
    out = oracle.build(str(repo), repo / "spec")
    assert [cmd[cmd.index("--") + 1:] for cmd in calls] == [[f":(literal){name}"]]
    assert part(out, "F-A-1")["changed_lines"] == 2
