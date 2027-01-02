"""Hard plans that once passed although two agents could write the same file or a task was not read."""
import contextlib
import io
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "agent-fleet-dispatcher-agent" / "scripts"))
import plan_check as pc  # noqa: E402

PLAN = """GOAL: a page
T1 | owner: a | writes: {} | needs: - | done: `make a` passes
T2 | owner: b | writes: {} | needs: - | done: `make b` passes
T3 | owner: reviewer | writes: none | needs: T1, T2 | done: review/findings.md exists
GATES: none
"""


def run(body):
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d, "plan.txt")
        if body is not None:
            p.write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = pc.main(["check", str(p)])
        return code, out.getvalue()


def test_patterns_that_can_match_the_same_file():
    for a, b in (("src/a.py", "src/*.py"), ("src/**", "src/x/y.ts"), ("**/*.py", "src/a.py"), ("src/**/t.py", "src/t.py"), ("src/*", "src/x/y.py"),
                 ("src/a*.py", "src/*b.py"), ("src/{a,b}.py", "src/b.py"), ("src/a.py", "./src/x/../a.py"), ("SRC/A.py", "src/a.py"),
                 ("`src/a.py`", "src/a.py"), ("src/c.py src/a.py", "src/a.py"), (".", "src/a.py"), ("src\\a.py", "src/a.py")):
        for x, y in ((a, b), (b, a)):
            code, text = run(PLAN.format(x, y))
            assert code == 1 and "can run at the same time" in text, (x, y, text)


def test_paths_that_cannot_meet_pass():
    for a, b in (("src/a.py", "src/*.ts"), ("src/*.py", "src/*.ts"), ("src/api/", "src/api2/"), ("src/*.py", "src/x/a.py"), ("**/*.py", "docs/a.md"),
                 ("src/a.{js,ts}", "src/a.py"), ("src/a*.py", "src/b*.py")):
        code, text = run(PLAN.format(a, b))
        assert code == 0, (a, b, text)


def test_a_task_that_is_not_read_is_an_error():
    good = PLAN.format("x/a.py", "x/b.py")
    for bad in (good.replace("T2 |", "- T2 |").replace("T1, T2", "T1"), good.replace("T2 | owner: b | writes", "T2 | owner: b | write"),
                good.replace("T2 |", "T1 |").replace("T1, T2", "T1"), good.replace("GATES: none", "GATES:")):
        code, text = run(bad)
        assert code == 1 and "FAIL" in text, (bad, text)


def test_plan_file_with_a_mark_and_missing_plan():
    good = PLAN.format("x/a.py", "x/b.py").replace("needs: -", "needs: None")
    for raw in (good.encode("utf-8-sig"), good.encode("utf-16")):
        assert run(raw)[0] == 0, run(raw)[1]
    code, text = run(None)
    assert code == 2 and "nothing was checked" in text, text


def test_abbreviations_are_not_a_path_in_a_done_line():
    good = PLAN.format("x/a.py", "x/b.py")
    for done in ("all pages translated, e.g. the home page", "the copy is clear, i.e. a reader gets it", "tests and/or docs updated", "n/a"):
        code, text = run(good.replace("done: `make b` passes", "done: " + done))
        assert code == 1 and "T2: done line has nothing checkable" in text, (done, text)
    for done in ("e.g. `make b` passes", "docs/guide.md exists, i.e. the guide is written"):
        code, text = run(good.replace("done: `make b` passes", "done: " + done))
        assert code == 0, (done, text)
