import subprocess
import sys

import pytest

from traceability import Requirement, TestRun, find_gaps, html_report, read_requirements, read_tests

NEEDS = [{"id": "N1", "text": "need"}]


def requirement(safety=False, need="N1"):
    return Requirement("R1", "text", need, safety)


def a_test(result="passed", *ids):
    return TestRun("t", result, ids or ("R1",))


@pytest.mark.parametrize("safety, tests, gaps", [
    (False, [a_test()], []),
    (False, [], ["R1: not tested"]),
    (False, [a_test("skipped")], ["R1: not tested"]),
    (False, [a_test(), a_test("failed")], ["R1: failed"]),
    (True, [a_test()], ["R1: too few tests"]),
    (True, [a_test(), a_test("skipped")], ["R1: too few tests"]),
    (True, [a_test(), a_test()], []),
    (False, [a_test(), a_test("passed", "R9")], ["t: R9 does not exist"]),
    (False, [a_test(), TestRun("t", "passed", ())], ["t: belongs to no requirement"]),
])
def test_gaps(safety, tests, gaps):
    assert find_gaps(NEEDS, [requirement(safety)], tests) == gaps


def test_need_without_requirement_and_requirement_without_need():
    gaps = find_gaps(NEEDS, [requirement(need="N7")], [a_test()])
    assert gaps == ["N1: no requirement for this need", "R1: comes from N7, which does not exist"]


def test_reads_results(tmp_path):
    path = tmp_path / "results.xml"
    path.write_text("""<testsuites><testsuite>
      <testcase name="a"><properties><property name="requirement" value="R1"/></properties></testcase>
      <testcase name="b"><failure message="no"/></testcase>
      <testcase name="c"><skipped/></testcase>
    </testsuite></testsuites>""")
    assert read_tests(path) == [
        TestRun("a", "passed", ("R1",)), TestRun("b", "failed", ()), TestRun("c", "skipped", ())]


def test_the_same_id_twice_is_a_mistake(tmp_path):
    path = tmp_path / "r.csv"
    path.write_text("id,need,safety,text\nR1,N1,no,a\nR1,N1,no,b\n")
    with pytest.raises(ValueError, match="more than once: R1"):
        read_requirements(path)


def test_report_shows_text_and_not_html():
    page = html_report(NEEDS, [Requirement("R1", "<script>", "N1", False)], [])
    assert "&lt;script&gt;" in page and "<script>" not in page


def test_example_from_start_to_end(tmp_path):
    results = tmp_path / "results.xml"
    subprocess.run([sys.executable, "-m", "pytest", "-q", "example", f"--junitxml={results}"], check=True)
    run = subprocess.run([sys.executable, "traceability.py", "example/needs.csv", "example/requirements.csv", results],
                         capture_output=True, text=True)
    assert run.returncode == 1
    assert run.stdout.split("Gaps:")[1].split("\n")[1:-1] == [
        "  NEED-3: no requirement for this need", "  REQ-2: too few tests", "  REQ-5: not tested"]
