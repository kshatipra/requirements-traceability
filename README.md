# Requirements traceability

In car development, every requirement has to be traceable: which customer need does it come from, and which tests prove that it works? In practice this is often a big table that goes out of date. This script builds the table from the test results and lists the gaps.

![Report with three gaps](docs/report.png)

## Run it

Needs Python 3.12 or newer.

```
pip install -r requirements.txt
pytest example --junitxml results.xml
python traceability.py example/needs.csv example/requirements.csv results.xml --report report.html
```

The example is a small charge control for a battery. It has three gaps on purpose:

```
Gaps:
  NEED-3: no requirement for this need
  REQ-2: too few tests
  REQ-5: not tested
```

If there are gaps, the script ends with exit code 1, so a build server can stop there.

## How a test is connected to a requirement

With a marker in the test:

```python
@requirement("REQ-1")
def test_stops_when_too_hot(control):
    control.update(45.1)
    assert not control.charging
```

`conftest.py` makes pytest write the marker into its result file. `traceability.py` reads that file together with the two CSV files.

It reports

- needs without a requirement, and requirements without a need
- requirements that were not tested, or where a test failed. A skipped test doesn't count.
- safety requirements with fewer than two tests
- tests that belong to no requirement, or name one that doesn't exist

"At least two tests for safety" is a simple rule of this project. The real standards, such as ISO 26262, ask for much more than a number.

## Limits

The script sees that a test exists and passed. It can't judge whether the test is any good, so somebody still has to review that. Companies usually do this with tools such as DOORS or Polarion.

Tests: `pytest`
