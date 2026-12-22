# Home Assistant integration for XY Screens and See Max projector screens and lifts

![Python][python-shield]
[![GitHub Release][releases-shield]][releases]
[![License][license-shield]][license]
[![Maintainer][maintainer-shield]][maintainer]
[![Home Assistant][homeassistant-shield]][homeassistant]
[![Marketplace][marketplace-shield]][marketplace]  
[![GitHub Sponsors][github-shield]][github]
[![BuyMeCoffee][buymecoffee-shield]][buymecoffee]

The XY Screens integration lets you control XY Screens and See Max projector screens and projector lifts from Home Assistant.
It sends commands to the screen or lift over its serial or RS-485 interface.

[XY Screens](https://www.xyscreen.com/) and [See Max](https://seemaxscreen.com/) are OEM manufacturers of projector screens and lifts.
Their devices are sold around the world under various brand names.

## Use cases

- Lower the projector screen when your projector turns on, and raise it again when the movie ends.
- Lower a ceiling-mounted projector with a projector lift.
- Control the projector screen with your voice and from your dashboards.
- Lower the projector screen part of the way to fit what you're watching.

## Supported devices

The following projector screen is known to work:

- iVisions Electro M Series

The following projector screens and lifts haven't been tested, but use the same protocol according to their documentation:

- XY Screens
  - iVisions Electro L/XL/Pro/HD Series
  - iVisions PL Series projector lift
  - Elite Screens
  - KIMEX
  - DELUXX
  - Telon
- See Max
  - ScreenPro
  - Monoprice
  - Grandview
  - Dragonfly
  - WS Screens
  - Cirrus Screens
  - Lumien
  - Celexon

Other projector screens and lifts that use the following protocol work too.

### Protocol

The protocol uses 2400 baud, 8 data bits, no parity, and 1 stop bit (8N1).
Each command is 5 bytes long:

- Up: `0xFF 0xXX 0xXX 0xXX 0xDD`
- Down: `0xFF 0xXX 0xXX 0xXX 0xEE`
- Stop: `0xFF 0xXX 0xXX 0xXX 0xCC`

`0xXX 0xXX 0xXX` is the 3-byte address of the device.
The default address is `0xAA 0xEE 0xEE` for XY Screens devices and `0xEE 0xEE 0xEE` for See Max devices.

## Prerequisites

Home Assistant needs a serial connection to the projector screen or lift.
Use one of the following ways to connect it.

### RS-485 to USB adapter

Connect an RS-485 to USB adapter to the RJ25 connector of the projector screen or lift: position 5 to D+ and position 6 to D-.

![Diagram of the RJ25 connector, with position 5 connected to D+ and position 6 connected to D-](https://raw.githubusercontent.com/rrooggiieerr/homeassistant-xyscreens/main/wiring.png)

I use this inexpensive USB RS-485 adapter, which you can find on [AliExpress](https://s.click.aliexpress.com/e/_c3kqcPN1) (affiliate link).

![Photo of a USB RS-485 adapter with D+ and D- screw terminals](https://raw.githubusercontent.com/rrooggiieerr/homeassistant-xyscreens/main/usb-rs485.png)

Check the documentation of your projector screen or lift for how to wire it.

### Serial to USB adapter

If your projector screen or lift has a serial port, connect it with a serial to USB adapter.
Check the documentation of your projector screen or lift for how to wire it.

### Serial or RS-485 to Ethernet or Wi-Fi bridge

A bridge is useful when the projector screen or lift isn't close to your Home Assistant server.
You can build your own bridge with [esp-link](https://github.com/jeelabs/esp-link), or buy one like the [CDEBYTE NA111-E](https://www.cdebyte.com/products/NA111-E/2).

1. Connect the D+ and D- lines of the projector screen or lift to the matching terminals of the bridge.
   Check the documentation of your projector screen or lift for how to wire it.
2. Set the bridge to 2400 baud, 8 data bits, no parity, and 1 stop bit.

When you add the projector screen or lift, enter `socket://IP_ADDRESS:PORT` or `rfc2217://IP_ADDRESS:PORT` as the serial port, depending on which protocol your bridge supports.

### ESPHome Serial Proxy

Connect a MAX485 transceiver module to an ESP32 and install [ESPHome Serial Proxy](https://esphome.io/components/serial_proxy/) on it.

When you add the projector screen or lift, enter `esphome://IP_ADDRESS:PORT/?port_name=PORT_NAME` as the serial port.

<!-- ha-marketplace:exclude-start -->
## Installation

This integration requires Home Assistant 2026.12 or later.

### Marketplace

The recommended way to install this Home Assistant integration is by using [Marketplace][marketplace].
Select the following button to open the integration directly on the Marketplace page.

[![Install XY Screens from Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=rrooggiieerr&repository=homeassistant-xyscreens&category=integration)

Or follow these steps:

1. In Home Assistant, go to **Settings** > **Marketplace**.
2. Search for `XY Screens`.
3. Open the **XY Screens** repository page and select **Install**.
4. Confirm the installation.
5. Restart Home Assistant.

### Manual installation

1. Copy the `custom_components/xyscreens` directory of this repository into the `config/custom_components/` directory of your Home Assistant installation.
2. Restart Home Assistant.

<!-- ha-marketplace:exclude-end -->

## Configuration

Add each projector screen or lift separately:

1. Go to [**Settings** > **Devices & services**](https://my.home-assistant.io/redirect/integrations/).
2. In the bottom right corner, select [**Add integration**](https://my.home-assistant.io/redirect/config_flow_start?domain=xyscreens).
3. From the list, select **XY Screens**.
4. Fill in the form and select **Submit**.

<img src="https://raw.githubusercontent.com/rrooggiieerr/homeassistant-xyscreens/main/screenshot_add_device.png" alt="Screenshot of the XY Screens setup form, with the serial port, address, device type, open time, close time, and invert behavior fields" width="305"/>

The form asks for the following:

- **Serial port**: The serial port the projector screen or lift is connected to.
  Select a detected port, or enter a device path like `/dev/ttyUSB0` or a URL for a bridge or ESPHome Serial Proxy, as described under [Prerequisites](#prerequisites).
- **Address**: The 6-character hexadecimal address of the device.
  Select `AAEEEE` for XY Screens devices or `EEEEEE` for See Max devices, or enter the address of your device.
- **Device type**: Whether the device is a projector screen or a projector lift.
- **Open time**: The number of seconds the projector screen or lift takes to move all the way down.
- **Close time**: The number of seconds the projector screen or lift takes to move all the way up.
- **Invert behavior**: Whether opening the cover lowers the projector screen or lift, instead of raising it.
  See [Open and close](#open-and-close).

Several projector screens and lifts can share one RS-485 bus.
Add each of them with the same serial port and its own address.

### Changing the settings

You can change all settings except the device type after you've added the projector screen or lift:

1. Go to [**Settings** > **Devices & services**](https://my.home-assistant.io/redirect/integrations/) and select **XY Screens**.
2. Next to the projector screen or lift, select the three dots (⋮) menu, then select **Reconfigure**.
3. Change the settings and select **Submit**.

## Supported functionality

The integration adds a device for each projector screen or lift, with one cover entity.

### Cover

The cover entity can:

- Open and close the projector screen or lift.
- Stop it.
- Move it to a position.

It shows whether the projector screen or lift is open, opening, closing, or closed, and its position.
The device doesn't report back, so Home Assistant shows an assumed state and position.

### Open and close

Home Assistant covers work like roller blinds, garage doors, and curtains: open means raised and closed means lowered.
For a projector screen this is the wrong way around, so you can choose how the cover behaves with **Invert behavior**.

By default, **Invert behavior** is turned off:

- `cover.open_cover` raises the projector screen or lift, and `cover.close_cover` lowers it.
- On your dashboard, the up arrow raises it and the down arrow lowers it.
- A voice command like "Open the projector screen" raises it.
- A lowered projector screen or lift has the state `closed`, but Home Assistant shows it as "Open".
- Position 100 means fully raised and position 0 fully lowered.

With **Invert behavior** turned on:

- `cover.open_cover` lowers the projector screen or lift, and `cover.close_cover` raises it.
- On your dashboard, the up arrow lowers it and the down arrow raises it.
- A voice command like "Open the projector screen" lowers it.
- A lowered projector screen or lift has the state `open`, and Home Assistant shows it as "Open".
- Position 100 means fully lowered and position 0 fully raised.

## Examples

The following examples assume **Invert behavior** is turned off.
If you turned it on, swap `cover.open_cover` and `cover.close_cover`, and use 100 minus the position.
Replace the entity IDs with your own.

### Lower the projector screen when the projector turns on

```yaml
alias: "Lower the projector screen when the projector turns on"
triggers:
  - trigger: state
    entity_id: media_player.projector
    to: "on"
actions:
  - action: cover.close_cover
    target:
      entity_id: cover.projector_screen
```

### Raise the projector screen when the projector turns off

```yaml
alias: "Raise the projector screen when the projector turns off"
triggers:
  - trigger: state
    entity_id: media_player.projector
    to: "off"
actions:
  - action: cover.open_cover
    target:
      entity_id: cover.projector_screen
```

### Lower the projector screen part of the way

This action lowers the projector screen to three quarters of its length, for example to fit a different aspect ratio:

```yaml
action: cover.set_cover_position
target:
  entity_id: cover.projector_screen
data:
  position: 25
```

## Data updates

The projector screens and lifts don't report their state or position, so the integration doesn't poll them.
Instead, it calculates the position from how long the projector screen or lift has been moving, and the **Open time** and **Close time** you set.
While it moves, the integration updates the state and position every second.
When Home Assistant restarts, it restores the last known position.

If a command fails because the serial port can't be opened, the cover becomes unavailable.
The integration then tries to open the serial port every 5 seconds, and the cover becomes available again once it succeeds.

## Known limitations

- The projector screens and lifts don't report their state or position.
  The position Home Assistant shows is calculated, so it can be slightly off.
  The difference is cleared each time the projector screen or lift moves all the way up or down.
- If you control the projector screen or lift in another way, like with its remote control, Home Assistant doesn't know.
  Its state and position then no longer match.
- Home Assistant can't check whether the projector screen or lift received a command.
  When you add it, and when the integration tries to reconnect, it only checks that the serial port can be opened.
- With **Invert behavior** turned off, voice commands and cover actions are the opposite of what you might expect for a projector screen.
  With it turned on, the dashboard arrows are.

## Troubleshooting

When you report a problem, add the diagnostics of the projector screen or lift:

1. Go to [**Settings** > **Devices & services**](https://my.home-assistant.io/redirect/integrations/) and select **XY Screens**.
2. Next to the projector screen or lift, select the three dots (⋮) menu, then select **Download diagnostics**.

<details>
<summary>"Failed to connect" when you add the projector screen or lift</summary>

### Description

Home Assistant can't open the serial port.

### Resolution

1. Check that the adapter is plugged in, and that you selected or entered the right serial port.
2. For a bridge or ESPHome Serial Proxy, check the URL, and check that Home Assistant can reach the device on your network.
3. Check that no other software is using the serial port.

</details>

<details>
<summary>The projector screen or lift doesn't move, and there's no error</summary>

### Description

The serial port opens, but the projector screen or lift doesn't act on the command.
The device doesn't reply to commands, so Home Assistant can't show an error.

### Resolution

1. Check the address.
   XY Screens devices use `AAEEEE` and See Max devices use `EEEEEE` by default.
   To change the address, see [Changing the settings](#changing-the-settings).
2. Check the wiring: position 5 of the RJ25 connector goes to D+, and position 6 to D-.
3. For a bridge, check that it's set to 2400 baud, 8 data bits, no parity, and 1 stop bit.

</details>

<details>
<summary>The position or state doesn't match the projector screen or lift</summary>

### Description

Home Assistant calculates the position, because the device doesn't report it.
It no longer matches when you use the remote control, or when the power was interrupted while the projector screen or lift was moving.

### Resolution

1. Raise or lower the projector screen or lift all the way from Home Assistant.
   This brings the position back in line.
2. If the position keeps drifting, time how long a full movement down and up takes, and update **Open time** and **Close time**.
   See [Changing the settings](#changing-the-settings).

</details>

<details>
<summary>The projector screen or lift is unavailable</summary>

### Description

A command failed because the serial port couldn't be opened.
Home Assistant ignores commands you send while it's unavailable.

### Resolution

The integration tries to open the serial port every 5 seconds, and the projector screen or lift becomes available again once it succeeds.
If it stays unavailable, check the adapter, bridge, or ESPHome Serial Proxy, and its connection to Home Assistant.

</details>

<details>
<summary>Open and close are the wrong way around</summary>

### Resolution

Turn **Invert behavior** on or off.
See [Changing the settings](#changing-the-settings) and [Open and close](#open-and-close).

</details>

## Removing the integration

This integration follows standard integration removal. No extra steps are required.

1. Go to [**Settings** > **Devices & services**](https://my.home-assistant.io/redirect/integrations/) and select **XY Screens**.
2. Next to the projector screen or lift you want to remove, select the three dots (⋮) menu and select **Delete**.

If you no longer need the integration, also remove its files after you've deleted all projector screens and lifts:

- If you installed it through the Marketplace, go to **Settings** > **Marketplace**.
  Next to **XY Screens, See Max (and others?) projector screens and lifts**, select the three dots (⋮) menu and select **Uninstall**.
  Then restart Home Assistant.
- If you installed it manually, delete the `custom_components/xyscreens` directory and restart Home Assistant.

## Contributing and supporting this project

Are you enjoying this Home Assistant integration?
There are several ways you can contribute to the project, help other users, or support my work.

### Contribute your projector screen brand and model

Is your projector screen supported by this Home Assistant integration but not listed under
[Supported devices](#supported-devices)? Let me know your projector screen brand and model so I can
improve the overview of supported projector screens and lifts.

### Contribute a translation

Would you like to use this integration in your own language?
You can help by adding a translation file to the `custom_components/xyscreens/translations` directory and submitting it in a pull request.

For more information, see [translating Home Assistant integrations](https://contributors.home-assistant.io/core/integrations/translations/).

### Star this integration

Help other Home Assistant and XY Screens users discover this integration by starring the GitHub repository.
Select **Star** in the upper-right corner of the [GitHub repository page](https://github.com/rrooggiieerr/homeassistant-xyscreens).

### Support my work

I’ve put a lot of time and effort into developing and maintaining this integration.
If you find it useful, please consider supporting its continued development by [sponsoring me on GitHub][github] or [buying me a coffee ☕️][buymecoffee].

Your support is greatly appreciated and helps keep me motivated to continue developing and maintaining this integration!

[![GitHub Sponsors][github-shield]][github]
[![BuyMeCoffee][buymecoffee-shield]][buymecoffee]

### Home Assistant support

Need some hands-on help with Home Assistant?
[Book a one-hour Q&A session](https://buymeacoffee.com/rrooggiieerr/e/447353) and I'll help you solve your Home Assistant-related questions.

Examples of what we can cover in one hour:

- A walkthrough of where to find things in the Home Assistant UI
- Installing and configuring a Home Assistant integration
- Explaining and creating scenes
- Explaining and creating a simple automation
- Installing a <abbr title="Zigbee Home Automation">ZHA</abbr> quirk to make an unsupported Zigbee device work with Home Assistant

For more complex issues, like recovering a crashed Home Assistant installation or providing support for Home Assistant integration developers, I may be able to help as well.
These requests can require more than one hour and may need to be arranged separately.

### Hire me

Would you like a Home Assistant integration developed for your product, or do you need an experienced Python developer for your project?

I'm available for freelance development work.
You can find my contact details on [my GitHub profile](https://github.com/rrooggiieerr).

[python-shield]: https://img.shields.io/badge/python-3670A0?style=for-the-badge&logo=python&logoColor=ffdd54
[releases]: https://github.com/rrooggiieerr/homeassistant-xyscreens/releases
[releases-shield]: https://img.shields.io/github/v/release/rrooggiieerr/homeassistant-xyscreens?style=for-the-badge
[license]: ./LICENSE.md
[license-shield]: https://img.shields.io/github/license/rrooggiieerr/homeassistant-xyscreens?style=for-the-badge
[maintainer]: https://github.com/rrooggiieerr
[maintainer-shield]: https://img.shields.io/badge/MAINTAINER-%40rrooggiieerr-41BDF5?style=for-the-badge
[homeassistant]: https://www.home-assistant.io/
[homeassistant-shield]: https://img.shields.io/badge/home%20assistant-%2341BDF5.svg?style=for-the-badge&logo=home-assistant&logoColor=white
[marketplace]: https://www.home-assistant.io/integrations/marketplace/
[marketplace-shield]: https://img.shields.io/badge/Marketplace-Default-41BDF5.svg?style=for-the-badge
[buymecoffee]: https://www.buymeacoffee.com/rrooggiieerr
[buymecoffee-shield]: https://img.shields.io/badge/Buy%20Me%20a%20Coffee-ffdd00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black
[github]: https://github.com/sponsors/rrooggiieerr
[github-shield]: https://img.shields.io/badge/sponsor-30363D?style=for-the-badge&logo=GitHub-Sponsors&logoColor=%23EA4AAA
