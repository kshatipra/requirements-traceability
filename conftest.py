"""Writes the requirement of each test into the result file of pytest (--junitxml)."""


def pytest_configure(config):
    config.addinivalue_line("markers", "requirement(*ids): the requirements this test checks")


def pytest_collection_modifyitems(items):
    for item in items:
        for marker in item.iter_markers("requirement"):
            item.user_properties += [("requirement", name) for name in marker.args]
