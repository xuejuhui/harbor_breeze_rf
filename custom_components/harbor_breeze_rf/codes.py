"""RF command values for the supported Harbor Breeze RF variants."""

from dataclasses import dataclass

from rf_protocols.codes.harbor_breeze.a25 import HarborBreezeA25Button

from .const import MODEL_ALTERNATE, MODEL_STANDARD


@dataclass(frozen=True, slots=True)
class HarborBreezeCommands:
    """Command values a Harbor Breeze RF variant responds to.

    A value of ``None`` means the variant has no such command, so the matching
    Home Assistant feature is not offered.
    """

    power: int
    light: int
    suck: int
    blow: int | None
    breeze: int | None
    speeds: tuple[int, int, int, int, int, int]


STANDARD_COMMANDS = HarborBreezeCommands(
    power=HarborBreezeA25Button.POWER,
    light=HarborBreezeA25Button.LIGHT,
    suck=HarborBreezeA25Button.SUCK,
    blow=HarborBreezeA25Button.BLOW,
    breeze=HarborBreezeA25Button.BREEZE,
    speeds=(
        HarborBreezeA25Button.FAN_1,
        HarborBreezeA25Button.FAN_2,
        HarborBreezeA25Button.FAN_3,
        HarborBreezeA25Button.FAN_4,
        HarborBreezeA25Button.FAN_5,
        HarborBreezeA25Button.FAN_6,
    ),
)

# Some A25 fans expect the power and speed codes with the second command bit
# cleared, and have no breeze or forward (blow) command. The light and reverse
# codes are identical to the standard set.
ALTERNATE_COMMANDS = HarborBreezeCommands(
    power=0b111100,
    light=0b011010,
    suck=0b111000,
    blow=None,
    breeze=None,
    speeds=(0b011100, 0b101100, 0b001100, 0b110100, 0b010100, 0b100100),
)

COMMANDS_BY_MODEL: dict[str, HarborBreezeCommands] = {
    MODEL_STANDARD: STANDARD_COMMANDS,
    MODEL_ALTERNATE: ALTERNATE_COMMANDS,
}
