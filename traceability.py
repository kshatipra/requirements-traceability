"""Connects customer needs, requirements and tests, and finds the gaps.

python traceability.py example/needs.csv example/requirements.csv results.xml --report report.html
"""

import argparse
import csv
import html
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

MIN_TESTS_FOR_SAFETY = 2  # own rule of this project, see README


@dataclass(frozen=True)
class TestRun:
    __test__ = False  # the name starts with Test, but pytest should not collect it

    name: str
    result: str  # passed, failed or skipped
    requirements: tuple[str, ...]


@dataclass
class Requirement:
    id: str
    text: str
    need: str     # the customer need it comes from
    safety: bool
    tests: list[TestRun] = field(default_factory=list)

    @property
    def status(self) -> str:
        ran = [test for test in self.tests if test.result != "skipped"]
        if any(test.result == "failed" for test in ran):
            return "failed"
        if not ran:
            return "not tested"
        if self.safety and len(ran) < MIN_TESTS_FOR_SAFETY:
            return "too few tests"
        return "ok"


def read_table(path: str) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    ids = [row["id"] for row in rows]
    twice = sorted({i for i in ids if ids.count(i) > 1})
    if twice:
        raise ValueError(f"{path}: used more than once: {', '.join(twice)}")
    return rows


def read_requirements(path: str) -> list[Requirement]:
    result = []
    for row in read_table(path):
        if row["safety"] not in ("yes", "no"):
            raise ValueError(f"{path}: {row['id']}: safety must be yes or no")
        result.append(Requirement(row["id"], row["text"], row["need"], row["safety"] == "yes"))
    return result


def read_tests(path: str) -> list[TestRun]:
    tests = []
    for case in ET.parse(path).getroot().iter("testcase"):
        if case.find("failure") is not None or case.find("error") is not None:
            result = "failed"
        elif case.find("skipped") is not None:
            result = "skipped"
        else:
            result = "passed"
        linked = tuple(p.get("value") for p in case.iter("property") if p.get("name") == "requirement")
        tests.append(TestRun(case.get("name"), result, linked))
    return tests


def find_gaps(needs: list[dict], requirements: list[Requirement], tests: list[TestRun]) -> list[str]:
    """Links the tests to their requirements and returns everything that is not as it should be."""
    by_id = {requirement.id: requirement for requirement in requirements}
    need_ids = {need["id"] for need in needs}
    gaps = []
    for test in tests:
        if not test.requirements:
            gaps.append(f"{test.name}: belongs to no requirement")
        for name in test.requirements:
            if name in by_id:
                by_id[name].tests.append(test)
            else:
                gaps.append(f"{test.name}: {name} does not exist")
    for need in needs:
        if not any(requirement.need == need["id"] for requirement in requirements):
            gaps.append(f"{need['id']}: no requirement for this need")
    for requirement in requirements:
        if requirement.need not in need_ids:
            gaps.append(f"{requirement.id}: comes from {requirement.need or 'no need'}, which does not exist")
        if requirement.status != "ok":
            gaps.append(f"{requirement.id}: {requirement.status}")
    return gaps


PAGE = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<title>Traceability</title>
<style>
  body {{ font: 16px/1.5 system-ui, sans-serif; max-width: 62rem; margin: 2rem auto; padding: 0 1rem; color: #222 }}
  table {{ border-collapse: collapse; width: 100% }}
  th, td {{ text-align: left; vertical-align: top; padding: .5rem .8rem .5rem 0; border-bottom: 1px solid #ddd }}
  .bad {{ color: #b00020; font-weight: 600 }}
</style>
<h1>Traceability</h1>
<p>{ok} of {total} requirements are fully tested.</p>
<h2>Gaps</h2>
{gaps}
<h2>All requirements</h2>
<table>
<tr><th>Need</th><th>Requirement</th><th>Tests</th><th>Status</th></tr>
{rows}
</table>
</html>
"""


def html_report(needs: list[dict], requirements: list[Requirement], gaps: list[str]) -> str:
    esc = html.escape
    texts = {need["id"]: need["text"] for need in needs}
    rows = []
    for r in requirements:
        tests = "<br>".join(f"{esc(t.name)} ({t.result})" for t in r.tests) or "none"
        rows.append(
            f"<tr><td>{esc(r.need)}<br>{esc(texts.get(r.need, ''))}</td>"
            f"<td>{esc(r.id)}{' (safety)' if r.safety else ''}<br>{esc(r.text)}</td><td>{tests}</td>"
            f"<td class=\"{'ok' if r.status == 'ok' else 'bad'}\">{r.status}</td></tr>")
    gap_list = "<ul>" + "".join(f"<li>{esc(gap)}</li>" for gap in gaps) + "</ul>" if gaps else "<p>None.</p>"
    return PAGE.format(ok=sum(r.status == "ok" for r in requirements), total=len(requirements),
                       gaps=gap_list, rows="\n".join(rows))


def main() -> int:
    parser = argparse.ArgumentParser(description="Finds gaps between needs, requirements and tests.")
    parser.add_argument("needs")
    parser.add_argument("requirements")
    parser.add_argument("results", help="JUnit XML file from the test run")
    parser.add_argument("--report", help="also write a web page to this file")
    arguments = parser.parse_args()
    try:
        needs = read_table(arguments.needs)
        requirements = read_requirements(arguments.requirements)
        tests = read_tests(arguments.results)
    except (OSError, KeyError, ValueError, ET.ParseError) as error:
        print(f"cannot read the input: {error}", file=sys.stderr)
        return 2

    gaps = find_gaps(needs, requirements, tests)
    for requirement in requirements:
        print(f"{requirement.id}  {requirement.status:13}  {requirement.text}")
    print()
    print("\n".join(["Gaps:", *(f"  {gap}" for gap in gaps)]) if gaps else "No gaps.")
    if arguments.report:
        with open(arguments.report, "w", encoding="utf-8") as file:
            file.write(html_report(needs, requirements, gaps))
    return 1 if gaps else 0


if __name__ == "__main__":
    sys.exit(main())
