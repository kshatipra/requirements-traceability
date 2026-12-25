"""Each test says with @requirement which requirement it checks."""

import pytest

from example.battery import ChargeControl

requirement = pytest.mark.requirement


@pytest.fixture
def control():
    return ChargeControl()


@requirement("REQ-1")
def test_stops_when_too_hot(control):
    control.update(45.1)
    assert not control.charging


@requirement("REQ-1")
def test_still_charges_at_the_limit(control):
    control.update(45.0)
    assert control.charging


@requirement("REQ-2")
def test_stops_without_a_sensor_value(control):
    control.update(None)
    assert not control.charging


@requirement("REQ-3", "REQ-4")
def test_waits_until_the_battery_is_cool(control):
    control.update(50)
    control.update(41)
    assert not control.charging and control.warning_lamp
    control.update(39)
    assert control.charging and not control.warning_lamp
