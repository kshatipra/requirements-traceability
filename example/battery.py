"""The small example system: decides whether a battery may be charged."""

STOP_ABOVE = 45.0   # °C
START_BELOW = 40.0  # °C
SENSOR_RANGE = (-40.0, 125.0)  # anything outside means that the sensor is broken


class ChargeControl:
    def __init__(self):
        self.charging = True
        self.last_stop: str | None = None

    @property
    def warning_lamp(self) -> bool:
        return not self.charging

    def update(self, temperature: float | None) -> None:
        if temperature is None or not SENSOR_RANGE[0] <= temperature <= SENSOR_RANGE[1]:
            self._stop("sensor")
        elif temperature > STOP_ABOVE:
            self._stop("too hot")
        elif temperature < START_BELOW:
            self.charging = True

    def _stop(self, reason: str) -> None:
        self.charging = False
        self.last_stop = reason
