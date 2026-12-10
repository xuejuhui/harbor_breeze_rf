"""Constants for the Harbor Breeze RF integration."""

from typing import Final

from rf_protocols import ModulationType

DOMAIN: Final = "harbor_breeze_rf"

CONF_TRANSMITTER: Final = "transmitter"
CONF_MODEL: Final = "model"
CONF_POWER_SENSOR: Final = "power_sensor"
CONF_POWER_THRESHOLD: Final = "power_threshold"
DEFAULT_POWER_THRESHOLD_W: Final = 5.0

MODEL_STANDARD: Final = "standard"
MODEL_ALTERNATE: Final = "alternate"
MODELS: Final = [MODEL_STANDARD, MODEL_ALTERNATE]
DEFAULT_MODEL: Final = MODEL_STANDARD

PRESET_MODE_BREEZE: Final = "breeze"

DATA_ENTITIES: Final = f"{DOMAIN}_entities"
DATA_TRANSMIT_LOCK: Final = f"{DOMAIN}_transmit_lock"

ADDRESS_MIN: Final = 0
ADDRESS_MAX: Final = 8191
DEFAULT_ADDRESS: Final = 0

FREQUENCY: Final = 315_000_000
MODULATION: Final = ModulationType.OOK
