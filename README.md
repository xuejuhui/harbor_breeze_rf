# Harbor Breeze

[![GitHub release](https://img.shields.io/github/v/release/xuejuhui/harbor_breeze?style=flat-square)](https://github.com/xuejuhui/harbor_breeze/releases)
[![Tests](https://img.shields.io/github/actions/workflow/status/xuejuhui/harbor_breeze/tests.yaml?style=flat-square&label=tests)](https://github.com/xuejuhui/harbor_breeze/actions/workflows/tests.yaml)
[![hassfest](https://img.shields.io/github/actions/workflow/status/xuejuhui/harbor_breeze/hassfest.yaml?style=flat-square&label=hassfest)](https://github.com/xuejuhui/harbor_breeze/actions/workflows/hassfest.yaml)
[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg?style=flat-square)](https://hacs.xyz/)

Control Harbor Breeze A25 ceiling fans from Home Assistant by sending their
315 MHz RF remote codes through a radio frequency transmitter, such as a
Broadlink RM4 Pro. No cloud account and no extra hardware beyond the
transmitter you already use for RF.

## Features

- Fan on/off, six speeds, `breeze` preset and forward/reverse direction.
- Fan light on/off.
- Two code sets, so fans that use different A25 variants work too.
- `harbor_breeze.sync` action to correct the assumed state without sending RF.

## Requirements

- Home Assistant 2026.12.1 or newer, which ships the `radio_frequency`
  integration.
- A radio frequency transmitter entity that supports 315 MHz OOK, for example a
  Broadlink RM4 Pro set up with the `broadlink` integration.

## Installation

**Method 1 — Marketplace / HACS.** Open **Settings** > **Marketplace**, search
for **Harbor Breeze** and select **Install**. Restart Home Assistant when
prompted.

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=xuejuhui&repository=harbor_breeze&category=integration)

**Method 2 — add by link.** If the repository is not in the store yet, select
**Add from link** in the upper-right corner of the Marketplace, enter
`https://github.com/xuejuhui/harbor_breeze`, add it, then install it from the
repository page.

**Method 3 — manual.** Download the [latest
release](https://github.com/xuejuhui/harbor_breeze/releases/latest), copy
`custom_components/harbor_breeze` into `/config/custom_components/` and restart
Home Assistant.

Then go to **Settings** > **Devices & services** > **Add integration** and
select **Harbor Breeze**.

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

## Updating

New versions appear as an update in the Marketplace and as the
`update.harbor_breeze` entity. Install the update there and restart Home
Assistant; your config entries and entity IDs are kept.

If you installed manually, download the latest release and replace the
`custom_components/harbor_breeze` folder, then restart.

If no update appears, open the repository page in the Marketplace: that
refreshes its GitHub data. Marketplace only refreshes installed custom
repositories in the background (every 48 hours) when its GitHub account is
connected, and the generic "check for updates" does not refresh them.

## Syncing the assumed state

RF is one-way and the remote only sends toggles, so an entity can drift from the
physical fan, for example after someone uses the wall switch. The
`harbor_breeze.sync` action records the real state without sending anything:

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
`state`, fans accept `state` plus the optional fan fields. This is also the fix
for a light that appears reversed: sync it to the state the physical light is
actually in.

## Troubleshooting

**The integration does not appear in Add integration.** Restart Home Assistant
after installing and refresh the browser. If it still does not appear, check
`grep -i harbor_breeze /config/home-assistant.log`.

**No compatible transmitters.** The integration needs a transmitter that
supports 315 MHz OOK. Add or enable your Broadlink RM4 Pro first; its
`radio_frequency.*` entity must exist before setup.

**The fan ignores on/off or speed.** The address is wrong or the fan uses the
alternate code set. Try **Reconfigure** with the other model, and re-check the
address against the receiver's DIP switches.

**The light toggles the wrong way.** The light command is a toggle and cannot
report back. Run `harbor_breeze.sync` once with `state` set to the physical
state.

**Commands sometimes miss.** Another 315 MHz device may be transmitting at the
same moment; repeating the action is safe.

Enable debug logging when reporting an issue:

```yaml
logger:
  logs:
    custom_components.harbor_breeze: debug
    homeassistant.components.radio_frequency: debug
```

## Notes

- Only the A25 remote protocol is supported: a six-speed fan with a light
  toggle, and on some variants a breeze mode and forward direction.
- Both entities are `assumed_state`. RF transmission is one-way, so Home
  Assistant cannot read back what the fan is doing. The last state you set is
  restored after a restart.

## Development

```bash
uv venv --python 3.14.2
uv pip install -r requirements_test.txt
uv run pytest
```

`requirements_test.txt` uses `pytest-homeassistant` with the `radio-frequency`
extra. Its version tracks Home Assistant, so bump both together; the pin also
sets the minimum version in `hacs.json`.
