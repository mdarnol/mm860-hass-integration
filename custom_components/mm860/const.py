"""Constants for the Mantel Mount MM860 integration."""

DOMAIN = "mm860"

UNIT_DEGREES = "°"
UNIT_AMPERE = "A"
UNIT_MILLIAMPERE = "mA"

DEFAULT_PORT = 81
DEFAULT_SCAN_INTERVAL = 5
CONF_SCAN_INTERVAL = "scan_interval"

RESPONSE_TIMEOUT = 3.0  # Seconds to wait for a UDP reply (must be < DEFAULT_SCAN_INTERVAL)

MAX_ELEVATION_DEGREES = 90.0  # Default maximum elevation in degrees

EVENT_DESCRIPTIONS: dict[int, str] = {
    1: "RF remote",
    2: "Serial",
    3: "Temperature",
    4: "TV current",
}

FAULT_DESCRIPTIONS: dict[int, str] = {
    # Fault code 0 ("no fault") is intentionally absent: the fault_description
    # sensor returns None for code 0; the fault_present binary sensor covers
    # the boolean "is there a fault?" question.
    1: "Mount not in home position at power-up",
    2: "Left actuator hall timeout",
    3: "Right actuator hall timeout",
    4: "Left actuator overheat",
    5: "Right actuator overheat",
    6: "Left actuator over-current",
    7: "Right actuator over-current",
    8: "Left actuator collision detected",
    9: "Right actuator collision detected",
    10: "Temperature sensor fault",
    11: "Excess temperature",
}
