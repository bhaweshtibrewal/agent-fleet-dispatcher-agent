"""Plain-assert tests for plan_check.py with an invented plan."""
import contextlib
import io
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "agent-fleet-dispatcher-agent" / "scripts"))
import plan_check  # noqa: E402

GOOD = """GOAL: a bird-count page with a form and an API
T1 | owner: api-builder | writes: server/birds/, tests/birds/ | needs: - | done: `pytest tests/birds -q` passes
T2 | owner: ui-builder | writes: web/birds/form.tsx | needs: - | done: web/birds/form.tsx exists and `npm test -- birds` passes
T3 | owner: reviewer | writes: none | needs: T1, T2 | done: review/findings.md exists
GATES: none
"""


def test_good_plan_passes_with_waves():
    errors, warnings, layers = plan_check.check(plan_check.parse(GOOD))
    assert errors == [] and warnings == [], (errors, warnings)
    assert layers == [["T1", "T2"], ["T3"]]


def test_parallel_write_clash_folder_and_file():
    bad = GOOD.replace("writes: web/birds/form.tsx", "writes: server/birds/models.py")
    errors, _, _ = plan_check.check(plan_check.parse(bad))
    assert any("T1 and T2" in e for e in errors), errors


def test_sequenced_tasks_may_share_a_path():
    seq = GOOD.replace("writes: web/birds/form.tsx | needs: -", "writes: server/birds/models.py | needs: T1")
    errors, _, layers = plan_check.check(plan_check.parse(seq))
    assert errors == [], errors
    assert layers == [["T1"], ["T2"], ["T3"]]


def test_owner_needs_done_and_cycles():
    bad = (GOOD.replace("owner: api-builder", "owner: api-builder, db-builder")
           .replace("needs: T1, T2", "needs: T1, T9")
           .replace("done: web/birds/form.tsx exists and `npm test -- birds` passes", "done: it looks good"))
    errors, _, _ = plan_check.check(plan_check.parse(bad))
    joined = "\n".join(errors)
    assert "T1: needs exactly one owner" in joined
    assert "unknown task T9" in joined
    assert "T2: done line is vague" in joined
    cyc = GOOD.replace("T1 | owner: api-builder | writes: server/birds/, tests/birds/ | needs: -",
                       "T1 | owner: api-builder | writes: server/birds/, tests/birds/ | needs: T3")
    errors, _, _ = plan_check.check(plan_check.parse(cyc))
    assert any("circular" in e for e in errors), errors


def test_missing_goal_gates_and_review():
    text = "T1 | owner: a | writes: x.py | needs: - | done: `make test` passes\n" \
           "T2 | owner: b | writes: y.py | needs: - | done: y.py exists\n"
    errors, warnings, _ = plan_check.check(plan_check.parse(text))
    assert any("GOAL" in e for e in errors) and any("GATES" in e for e in errors)
    assert any("no review task" in w for w in warnings)


def test_size_rules():
    assert plan_check.size(files=1)[0] == "S"
    assert plan_check.size(files=4)[0] == "M"
    assert plan_check.size(files=4, risky=True)[0] == "L"
    assert plan_check.size(areas=3)[0] == "L"
    assert plan_check.size(research=True, risky=True)[0] == "R"


def test_cli_exit_codes():
    with tempfile.TemporaryDirectory() as tmp:
        p = pathlib.Path(tmp) / "plan.txt"
        p.write_text(GOOD, encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assert plan_check.main(["check", str(p)]) == 0
            assert plan_check.main(["size", "--files", "5"]) == 0
        assert "wave 1: launch together -> T1, T2" in out.getvalue()
        p.write_text(GOOD.replace("GATES: none\n", ""), encoding="utf-8")
        sink = io.StringIO()
        with contextlib.redirect_stdout(sink):
            assert plan_check.main(["check", str(p)]) == 1


def _done_errors(done):
    plan = GOOD.replace("done: review/findings.md exists", "done: " + done)
    errors, _, _ = plan_check.check(plan_check.parse(plan))
    return [e for e in errors if e.startswith("T3:")]


def test_vague_done_lines_fail():
    assert _done_errors("review passes"), "the word pass alone must not count"
    assert _done_errors("3 screens"), "a bare number without a unit or comparison must not count"


def test_number_with_unit_or_comparison_passes():
    assert _done_errors(">= 3 rows in the summary table") == []
    assert _done_errors("under 200 ms on the second load") == []
