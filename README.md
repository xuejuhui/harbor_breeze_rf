# Harbor Breeze RF (Unofficial)

Unofficial Home Assistant integration for Harbor Breeze ceiling fans that use
the **A25 remote protocol** only. It sends the fan's 315 MHz RF remote codes
through a transmitter you already have, such as a Broadlink RM4 Pro. Not
affiliated with Harbor Breeze.

Fan on/off, six speeds, `breeze` preset, forward/reverse, and light on/off.

## Requirements

- Home Assistant 2026.12.1 or newer.
- A 315 MHz OOK transmitter entity, for example a Broadlink RM4 Pro set up
  with the `broadlink` integration.

## Installation

**HACS:** add `https://github.com/xuejuhui/harbor_breeze_rf` as a custom
repository, then install **Harbor Breeze RF (Unofficial)**.

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=xuejuhui&repository=harbor_breeze_rf&category=integration)

**Manual:** copy `custom_components/harbor_breeze_rf` into
`/config/custom_components/` and restart Home Assistant.

Then go to **Settings > Devices & services > Add integration** and select
**Harbor Breeze RF (Unofficial)**.

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=harbor_breeze_rf)

## Setup

Pick the transmitter entity, then enter the fan's receiver address (0–8191).
The address is set with DIP switches on the receiver (or the remote's battery
compartment); the remote and receiver share it. Several fans can share one
transmitter if their addresses differ.

Pick the code set:

- **Standard** — default A25 set, with `breeze` preset and forward direction.
- **Alternate** — use this if power/speed do nothing but the light works. No
  `breeze` preset or forward direction.

Change transmitter, address, or code set later with **Reconfigure**.

## Syncing assumed state

RF is one-way, so Home Assistant cannot read back the fan's real state (for
example after using the wall switch or remote). Use the `sync` action to
record the real state without sending anything:

```yaml
action: harbor_breeze_rf.sync
target:
  entity_id: fan.office_fan
data:
  state: "on"
  percentage: 33
  direction: reverse
```

Lights accept only `state`. This also fixes a light that toggles the wrong
way: sync it to the physical state once.

## Notes

- Only the A25 protocol is supported — other Harbor Breeze remotes/fans will
  not work.
- Entities are `assumed_state`; the last set state is restored after a restart.
