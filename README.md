# Mantel Mount MM860 — Home Assistant Integration

A [Home Assistant](https://www.home-assistant.io/) custom component for the **MantelMount MM860** motorised TV wall-mount controller.

[![HACS Custom Repository](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://hacs.xyz)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-%E2%89%A52024.1-blue.svg)](https://www.home-assistant.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

---

## Overview

The MM860 controller communicates over UDP on your local network. This integration polls the device every 5 seconds (configurable) and exposes full mount control through standard Home Assistant entity types — no YAML required.

**Supported features**

- Deploy and stow the mount via a **Cover** entity (open = deployed, closed = stowed)
- Set an absolute elevation (0 – 90°) and azimuth (−90° – +90°) position
- Recall and save up to three memory positions
- Jog the mount in any direction and stop mid-move
- Monitor temperature, motor currents, TV power state, and fault codes
- Enable / disable **Auto Lowering Power Sensing (ALPS)**

---

## Requirements

| Requirement | Notes |
|---|---|
| Home Assistant | ≥ 2024.1.0 |
| MM860 controller | Network connectivity enabled in the MM860 app |
| Network | HA host must be able to reach the MM860 on UDP port 81 (default) |

No additional Python packages are required — the integration uses only standard-library `asyncio` UDP sockets.

---

## Installation

### Via HACS (recommended)

1. Open HACS → **Integrations**.
2. Click the three-dot menu (⋮) → **Custom repositories**.
3. Add `https://github.com/raptor/hass_mm860` with category **Integration**.
4. Search for **Mantel Mount MM860** and click **Download**.
5. Restart Home Assistant.

### Manual

1. Copy the `custom_components/mm860` directory into your HA configuration folder:
   ```
   <config>/custom_components/mm860/
   ```
2. Restart Home Assistant.

---

## Configuration

1. Go to **Settings → Devices & Services → Add Integration**.
2. Search for **Mantel Mount MM860**.
3. Enter the details:

   | Field | Default | Description |
   |---|---|---|
   | **Host** | — | IP address or hostname of the MM860 controller |
   | **UDP Port** | `81` | UDP port the MM860 listens on |
   | **Poll interval** | `5` | Seconds between status polls (5 – 60) |

4. Click **Submit**. HA will attempt a status query to verify connectivity.

> **Tip:** After setup you can change the port and poll interval via **Configure** on the integration card without re-entering the host.

---

## Entities

All entities belong to a single **Mantel Mount MM860** device. The firmware version reported by the mount is shown as the device software version.

### Cover

| Entity | Description |
|---|---|
| **Mount** | Open = deployed (recalls memory 1); Closed = stowed. Supports set-position (0 – 100 % maps to 0 – 90° elevation). |

### Sensors

| Entity | Unit | Category | Description |
|---|---|---|---|
| **Temperature** | °C | — | Internal controller temperature |
| **Elevation** | ° | — | Current elevation angle |
| **Azimuth** | ° | — | Current azimuth (pan) angle; negative = viewer's left |
| **TV Current** | mA | — | Current draw of the TV (used by ALPS) |
| **Fault** | — | Diagnostic | Human-readable fault description; unavailable when no fault is active |
| **Last Event** | — | Diagnostic | Source of the last mount command (RF remote, serial, temperature, TV current) |
| **Firmware** | — | Diagnostic | Controller firmware version string |
| **Left Actuator Position** | — | Diagnostic | Left actuator encoder count (0 – 6000) |
| **Right Actuator Position** | — | Diagnostic | Right actuator encoder count (0 – 6000) |
| **Last Memory Position** | — | Diagnostic | Index of the last recalled memory slot (0 – 3) |
| **Left Motor Current** | A | Diagnostic | Left motor current draw |
| **Right Motor Current** | A | Diagnostic | Right motor current draw |

### Binary Sensors

| Entity | Device Class | Category | Description |
|---|---|---|---|
| **TV Power** | `power` | — | On when the TV is detected as powered on |
| **Fault** | `problem` | — | On when any fault code is active |
| **Left At Limit** | — | Diagnostic | On when the left actuator has reached its travel limit |
| **Right At Limit** | — | Diagnostic | On when the right actuator has reached its travel limit |
| **Position Unknown** | — | Diagnostic | On when the controller reports that its position is unknown (e.g. after a power-cycle without a home run) |

### Number

| Entity | Range | Step | Description |
|---|---|---|---|
| **Azimuth** | −90° – +90° | 1° | Set the pan angle while preserving the current elevation |

### Buttons

| Entity | Description |
|---|---|
| **Home** | Move to the stowed (home) position |
| **Recall Memory 1 / 2 / 3** | Move to a saved memory position |
| **Save Memory 1 / 2 / 3** | Save the current position to a memory slot |
| **Clear Fault** | Clear the active fault code |
| **Jog Left / Right / Up / Down** | Jog the mount continuously in a direction |
| **Jog Stop** | Stop all movement immediately |

### Switch

| Entity | Description |
|---|---|
| **ALPS** | Enable / disable Auto Lowering Power Sensing. The MM860 does not report ALPS state, so this switch uses optimistic mode and tracks the last command sent. |

---

## Automation examples

### Auto-stow when TV turns off

```yaml
automation:
  - alias: "Stow mount when TV turns off"
    trigger:
      - platform: state
        entity_id: binary_sensor.mantel_mount_mm860_tv_power
        to: "off"
        for: "00:00:30"
    action:
      - action: cover.close_cover
        target:
          entity_id: cover.mantel_mount_mm860_mount
```

### Alert on fault

```yaml
automation:
  - alias: "Notify on MM860 fault"
    trigger:
      - platform: state
        entity_id: binary_sensor.mantel_mount_mm860_fault
        to: "on"
    action:
      - action: notify.mobile_app
        data:
          title: "MM860 Fault"
          message: "{{ states('sensor.mantel_mount_mm860_fault') }}"
```

---

## Troubleshooting

### "Unable to connect" during setup

- Confirm the IP address is correct and the MM860 controller is powered on.
- Ensure nothing is blocking UDP traffic on port 81 between HA and the MM860 (firewall, VLAN, etc.).
- The MM860 must have **network control enabled** — check the MantelMount app.

### Entities become unavailable after setup

- The integration polls every 5 seconds via UDP. A missed reply causes `UpdateFailed`; HA marks entities unavailable after several consecutive failures.
- Check that no other device on the network is sending UDP traffic to the MM860 at the same time (only one controller is supported at a time).

### Position Unknown binary sensor is on

- The mount has lost track of its position. Stow the mount (press **Home**) to complete a homing run; the sensor will clear once position is re-established.

### ALPS switch state is wrong after a restart

- The MM860 does not include ALPS state in its status response, so the switch resets to **off** on every HA restart. Send the desired state once after startup using an automation if persistence matters.

---

## Protocol notes

The MM860 controller uses a simple ASCII-over-UDP protocol on port 81. Commands are framed as `MM<cmd>\r`; status replies use the same prefix. Only the status query (`MMQ`) expects a reply; all other commands are fire-and-forget.

| Command | Description |
|---|---|
| `MMQ` | Query full status (CSV response) |
| `MMR<n>` | Recall position: 0 = stow, 1–3 = memory slot |
| `MMP<elev>,<azim>` | Move to absolute position (integer degrees) |
| `MMJ<n>` | Jog: 0=stop, 1=right, 2=up, 3=left, 4=down |
| `MMS<n>` | Save memory slot 1–3 |
| `MMC` | Clear fault |
| `MME<0\|1>` | Disable / enable ALPS |
| `MMG` | Query azimuth/elevation limits |

---

## Contributing

Bug reports and pull requests are welcome on [GitHub](https://github.com/raptor/hass_mm860).

---

## License

MIT — see [LICENSE](LICENSE) for details.
