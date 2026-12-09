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

- Home Assistant 2026.12.1 or newer, which ships the `radio_frequency`
  integration.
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

Finally, pick the code set:

- **Standard (breeze, forward/reverse)** is the default A25 code set.
- **Alternate (no breeze or forward)** is for fans that ignore the standard
  power and speed codes but do respond to the light. It has no `breeze` preset
  and no forward direction, so those controls are not offered.

If power and speed commands do nothing, switch to **Alternate** with
**Reconfigure** on the integration entry. Changing the transmitter, address or
model later also uses **Reconfigure**.

## Syncing the assumed state

Because the remote only sends toggles and the fan cannot report back, the
entities can drift out of sync with the physical fan, for example when someone
uses the wall switch. The `harbor_breeze.sync` action records the real state
without sending anything:

```yaml
action: harbor_breeze.sync
target:
  entity_id: light.office_harbor_breeze_fan_0_light
data:
  state: "off"
```

For a fan, the speed, direction and preset mode can be synced too:

```yaml
action: harbor_breeze.sync
target:
  entity_id: fan.office_harbor_breeze_fan_0
data:
  state: "on"
  percentage: 33
  direction: reverse
```

Only the fields that apply to the targeted entity are allowed: lights accept
`state`, fans accept `state` plus the optional fan fields.

## Notes

- Only the A25 remote protocol is supported (the 6-speed fan with a light
  toggle; some variants also have a breeze mode and forward direction).
- Commands can miss when another 315 MHz device transmits at the same moment.
  Repeating the action is safe.

## Development

```bash
uv venv --python 3.14.2
uv pip install -r requirements_test.txt
uv run pytest
```

`requirements_test.txt` uses `pytest-homeassistant` with the `radio-frequency`
extra. Its version tracks Home Assistant, so bump both together; the pin also
sets the minimum version in `hacs.json`.
