"""Constants for the Harbor Breeze RF integration."""

from typing import Final

from rf_protocols import ModulationType

DOMAIN: Final = "harbor_breeze"

CONF_TRANSMITTER: Final = "transmitter"

ADDRESS_MIN: Final = 0
ADDRESS_MAX: Final = 8191
DEFAULT_ADDRESS: Final = 0

FREQUENCY: Final = 315_000_000
MODULATION: Final = ModulationType.OOK
