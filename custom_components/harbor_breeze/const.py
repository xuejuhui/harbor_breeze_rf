"""Constants for the Harbor Breeze RF integration."""

from typing import Final

from rf_protocols import ModulationType

DOMAIN: Final = "harbor_breeze"

CONF_TRANSMITTER: Final = "transmitter"
CONF_MODEL: Final = "model"

MODEL_STANDARD: Final = "standard"
MODEL_ALTERNATE: Final = "alternate"
MODELS: Final = [MODEL_STANDARD, MODEL_ALTERNATE]
DEFAULT_MODEL: Final = MODEL_STANDARD

PRESET_MODE_BREEZE: Final = "breeze"

DATA_ENTITIES: Final = f"{DOMAIN}_entities"

ADDRESS_MIN: Final = 0
ADDRESS_MAX: Final = 8191
DEFAULT_ADDRESS: Final = 0

FREQUENCY: Final = 315_000_000
MODULATION: Final = ModulationType.OOK
