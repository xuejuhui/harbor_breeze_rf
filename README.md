# Harbor Breeze

Control Harbor Breeze A25 ceiling fans from Home Assistant by sending their
315 MHz RF remote codes through a radio frequency transmitter, such as a
Broadlink RM4 Pro.

## Entities

| Entity | What it does |
| --- | --- |
| Fan | On/off, 6 speeds, `breeze` preset, forward/reverse direction |
| Light | Toggles the fan light |

Both entities are `assumed_state`. RF transmission is one-way, so Home
Assistant cannot read back what the fan is doing. The last state you set is
restored after a restart.

## Requirements

- Home Assistant 2026.5 or newer, which ships the `radio_frequency` integration.
- A radio frequency transmitter entity that supports 315 MHz OOK, for example a
  Broadlink RM4 Pro set up with the `broadlink` integration.

## Installation

1. Go to **Settings** > **Marketplace** in Home Assistant.
2. In the upper-right corner, select **Add from link**.
3. Enter `https://github.com/xuejuhui/harbor_breeze` and select **Add**.
4. Open the repository and select **Install**.
5. Go to **Settings** > **Devices & services** > **Add integration** and select
   **Harbor Breeze**.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=harbor_breeze)

## Setup

Select the transmitter entity to send commands with, then enter the fan's
receiver address (0-8191).

The address is set on the fan's receiver, usually with a bank of DIP switches in
the canopy or the battery compartment of the remote. Use the address of the
remote you already paired with the fan: the remote and receiver share it.
Several fans can use the same transmitter as long as their addresses differ.

To change the transmitter or address later, use **Reconfigure** on the
integration entry.

## Notes

- Only the A25 remote protocol is supported (the 6-speed fan with a breeze
  mode and a light toggle).
- Commands can miss when another 315 MHz device transmits at the same moment.
  Repeating the action is safe.

## Development

```bash
uv venv --python 3.14
uv pip install -r requirements_test.txt
uv run pytest
```

The integration is tested against Home Assistant 2026.10 through
`pytest-homeassistant-custom-component`; `hacs.json` keeps the minimum
installed version at 2026.5, the first release with `radio_frequency`.
