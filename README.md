<p align="right"><b>🇬🇧 English</b> · <a href="README.de.md">🇩🇪 Deutsch</a></p>

<p align="center">
  <img src="docs/images/hero.png" alt="N.I.N.A. Pocket Companion – status display for N.I.N.A. on the LilyGO T-Display" width="100%">
</p>

<p align="center">
  <img alt="ESP32" src="https://img.shields.io/badge/ESP32-LilyGO%20T--Display-0b1530?style=for-the-badge&logo=espressif&logoColor=5ce1ff">
  <img alt="Arduino IDE" src="https://img.shields.io/badge/Arduino%20IDE-2.x-0b1530?style=for-the-badge&logo=arduino&logoColor=5ce1ff">
  <img alt="N.I.N.A. Advanced API" src="https://img.shields.io/badge/N.I.N.A.-Advanced%20API%20v2-0b1530?style=for-the-badge">
  <img alt="Read-only" src="https://img.shields.io/badge/Mode-Read--only-0b1530?style=for-the-badge&color=1a7f37">
  <img alt="Version" src="https://img.shields.io/badge/Version-0.3-0b1530?style=for-the-badge">
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-0b1530?style=for-the-badge"></a>
</p>

<p align="center">
  <b>Your astro rig's status – always in sight, right in your pocket.</b><br>
  An ESP32 with a 1.14″ display shows live what <a href="https://nighttime-imaging.eu/">N.I.N.A.</a> is doing:<br>
  session, camera, guiding, filter wheel, target and altitude curve – without walking back to the PC.
</p>

---

## ✨ Highlights

| | |
|---|---|
| 🔭 **A status display, not a remote** | The firmware sends nothing but `HTTP GET`. There is no code to start, stop, change or move anything. |
| 📡 **Auto-discovery** | Leave the host empty: the companion finds the N.I.N.A. PC on your local network by itself and remembers the address. |
| 📈 **Altitude curve** | ±4 hours around now, calculated from the mount's RA/Dec and your location – including the meridian transit. |
| 🧊 **Honest display** | Missing values show as `--`. If N.I.N.A. drops out for a moment, the last values stay visible and are marked `OLD`. |
| ⚡ **Calm, readable screen** | Large type for every value, flicker-free drawing. The keys keep working even when the network doesn't. |
| 🔋 **Battery & power saving** | Battery icon with charge level in the header. The display turns off after a configurable time and wakes on a key press – or by itself on important events. After 10 minutes without a key press, or with a long press on the right key, the companion goes into deep sleep. |
| 🌙 **Night mode** | Press both keys: everything turns red on black and heavily dimmed – your dark adaptation at the telescope stays intact. Five brightness levels, stored separately for day and night. |
| 🌍 **English or German** | All display texts exist in both languages, switched with one line in `secrets.h`. |
| 🧰 **Minimal hardware** | One LilyGO T-Display, optionally a battery – set up entirely in the Arduino IDE, [3D-printable case](hardware/gehaeuse) included. |

## 📱 Screens

<table>
  <tr>
    <td align="center"><img src="docs/images/screens/home.png" width="200" alt="Main menu"></td>
    <td align="center"><img src="docs/images/screens/system.png" width="200" alt="System status"></td>
    <td align="center"><img src="docs/images/screens/session.png" width="200" alt="Session"></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/images/screens/camera.png" width="200" alt="Camera"></td>
    <td align="center"><img src="docs/images/screens/guiding.png" width="200" alt="Guiding"></td>
    <td align="center"><img src="docs/images/screens/filter.png" width="200" alt="Filter wheel"></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/images/screens/object.png" width="200" alt="Object"></td>
    <td align="center"><img src="docs/images/screens/altitude.png" width="200" alt="Altitude curve"></td>
    <td align="center"><img src="docs/images/screens/about.png" width="200" alt="Info"></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/images/screens/night-session.png" width="200" alt="Night mode: session"></td>
    <td align="center"><img src="docs/images/screens/night-altitude.png" width="200" alt="Night mode: altitude curve"></td>
    <td align="center"><img src="docs/images/screens/brightness.png" width="200" alt="Brightness bar in the footer"></td>
  </tr>
</table>

> [!NOTE]
> These are **pixel-accurate mockups** with demo data: [`tools/render_mockups.py`](tools/render_mockups.py) draws them with the same coordinates, colours and 5×7 font as the real 135 × 240 display. The night images use the same red conversion as the firmware; the dimmed backlight can't be shown in a picture. The German interface is in [README.de.md](README.de.md).

## 📸 In use

<table>
  <tr>
    <td align="center" width="50%"><img src="docs/images/photos/companion-gehaeuse.jpg" alt="The companion in the current printed case in front of a guide scope, Info page with battery and N.I.N.A. address"></td>
    <td align="center" width="50%"><img src="docs/images/photos/companion-am-teleskop.jpg" alt="The companion in its first printed case at the telescope, system status with all devices OK"></td>
  </tr>
  <tr>
    <td align="center"><sub>Current case: flat lid, USB-C and keys free – Info page with battery and the N.I.N.A. PC it found.</sub></td>
    <td align="center"><sub>At the telescope – system status, all devices connected.</sub></td>
  </tr>
</table>

<p align="center"><sub>Both photos show the German display texts.</sub></p>

## 🧩 How it works

```mermaid
flowchart LR
    subgraph PC["N.I.N.A. PC"]
        N["N.I.N.A."] --- A["Advanced API<br/>port 1888"]
    end
    subgraph TD["LilyGO T-Display"]
        D["Auto-discovery"] --> P["Polling<br/>every 8 s"]
        P --> R["Display<br/>135 × 240"]
        B["Keys<br/>GPIO0 / GPIO35"] --> R
    end
    D -. "TCP probe + GET /version" .-> A
    P -- "HTTP GET only" --> A
```

## 🛠️ Hardware

| Part | Details |
|---|---|
| Board | Classic **LilyGO/TTGO T-Display**, ESP32, 1.14″ ST7789V, 135 × 240 px |
| Display | MOSI GPIO19 · CLK GPIO18 · CS GPIO5 · DC GPIO16 · RST GPIO23 · BL GPIO4 |
| Keys | GPIO0 (**NEXT**) · GPIO35 (**OPEN / BACK**) |
| Battery (optional) | LiPo 1100 mAh, 47 × 29 × 8 mm |
| Case | 3D-printable, see [`hardware/gehaeuse`](hardware/gehaeuse) |

<p align="center">
  <a href="hardware/gehaeuse"><img src="docs/images/case/turntable.gif" width="360" alt="Rotating render of the 3D-printable case with the display in the window"></a>
  <a href="hardware/gehaeuse"><img src="docs/images/case/exploded.png" width="360" alt="Exploded view: shell, battery, board with display, lid"></a>
</p>

Documentation: [LilyGO T-Display wiki](https://wiki.lilygo.cc/products/t-display-series/t-display/)

## 🚀 Quick start (Arduino IDE)

1. Open the **Arduino IDE** and install the **ESP32 board package by Espressif**.
2. Install these in the Library Manager:
   - `Adafruit GFX Library`
   - `Adafruit ST7735 and ST7789 Library`
   - `ArduinoJson` (version 7)

   Adafruit BusIO is installed along with them as a dependency.
3. Open [`NINA_Pocket_Companion/NINA_Pocket_Companion.ino`](NINA_Pocket_Companion/NINA_Pocket_Companion.ino), create `secrets.h` and configure it (see below).
4. Select the board **ESP32 Dev Module** and the right serial port, then upload. If in doubt: flash 4 MB, PSRAM disabled.
5. Enable the **Advanced API** plugin in N.I.N.A. The T-Display must be able to reach it on the same network (default port 1888; you may need to allow local access in the Windows firewall).

> [!TIP]
> To try it without N.I.N.A., set `DEMO_MODE = true`. Demo values are clearly marked as demo on the display.

## ⚙️ Configuration

**Private data** – WiFi credentials and location – goes into `NINA_Pocket_Companion/secrets.h`. The file is listed in `.gitignore` and never ends up on GitHub. Copy [`secrets_example.h`](NINA_Pocket_Companion/secrets_example.h) to `secrets.h` and fill in your values:

| Entry in `secrets.h` | Meaning |
|---|---|
| `SECRET_WIFI_SSID`, `SECRET_WIFI_PASS` | Your WiFi credentials |
| `SECRET_SITE_LAT`, `SECRET_SITE_LON` | Your observatory's location for the altitude curve in decimal degrees, east longitude positive. Deliberately preset to `NAN` so no wrong curve appears. |
| `NINA_LANGUAGE` | Language of the display texts: `LANG_EN` (default) or `LANG_DE` for German. |

Everything else is at the top of the sketch in the `CONFIGURE HERE` block:

| Constant | Meaning |
|---|---|
| `NINA_HOST` | IP of the N.I.N.A. PC – **leave empty for auto-discovery** |
| `NINA_PORT` | Advanced API port (default `1888`) |
| `DEMO_MODE` | `true` shows demo data without a network |
| `POLL_MS` | Polling interval in milliseconds (default 8000) |
| `DISPLAY_TIMEOUT_MIN` | Turn the display off after this many minutes without a key press (default 5, `0` = always on) |
| `DEEP_SLEEP_MIN` | Deep sleep after this many minutes without a key press, also during a session (default 10, `0` = never) |
| `BRIGHTNESS_DAY`, `BRIGHTNESS_NIGHT` | PWM values (0–255) of the 5 brightness levels for day and night mode |
| `POLL_MS_DISPLAY_OFF` | Polling interval while the display is off (default 30000) – saves power |
| `WAKE_ON_EVENTS` | Turn the display on by itself when the sequence ends, the connection is lost or the battery is low (default `true`) |
| `BATTERY_MONITOR` | Battery measurement on GPIO34 (default `true`; set to `false` if no battery is connected) |

> [!TIP]
> If `secrets.h` is missing, the sketch still compiles – with placeholders, i.e. without a WiFi connection.

### 📡 Auto-discovery

If `NINA_HOST` is empty, the companion looks for the N.I.N.A. PC by itself:

1. First it checks the **last address it found** (stored in flash) – usually that connects it right away.
2. If that doesn't answer, every address of its **own /24 network** is probed for an open `NINA_PORT` (8 parallel connection attempts, about 8 s for the whole network).
3. Every hit is confirmed with `GET /v2/api/version` before it is used.
4. If N.I.N.A. stays silent three times in a row – for example because the PC got a new IP via DHCP – the search starts again (at most once a minute).

Progress and the address found show on the main menu and on the **Info** page. The search runs in small steps, so the keys stay responsive.

## 🎮 Controls

| | GPIO0 (left) | GPIO35 (right) |
|---|---|---|
| **Main menu** | Move cursor | Open selection |
| **Sub-pages** | Next page | Back to the main menu |

Short presses act on **release**. On top of that there are three gestures that work on every page:

| Gesture | Effect |
|---|---|
| **Both keys** together | Night mode on/off |
| **Left long** (0.8 s) | Brightness one step up (1 → 5 → 1), shown briefly as a bar in the footer |
| **Right long** (5 s) | Deep sleep; from the first second the footer counts down (`OFF IN 4 S` …). Let go earlier and it was a short press. |

### 🌙 Night mode

In night mode the whole picture is converted to shades of red (brightness is kept, colours are not) and the backlight uses its own, very low levels. Day and night brightness are set separately. Mode and levels survive a restart and are shown on the **Info** page.

> [!IMPORTANT]
> GPIO0 is the BOOT pin: do **not** hold it while powering on or resetting.

### 💤 Display timeout

After `DISPLAY_TIMEOUT_MIN` minutes without a key press, backlight and display turn off. **The first key press only wakes it** – it doesn't page or open anything. In the background the companion keeps polling (less often, every 30 s), so current values are there right after waking.

With `WAKE_ON_EVENTS` the display turns itself on for important events and jumps to the matching page:

| Event | Page |
|---|---|
| Sequence finished or stopped | Session |
| N.I.N.A. unreachable twice in a row | System status |
| Battery at 10 % or less | Info |

### 😴 Deep sleep

After `DEEP_SLEEP_MIN` minutes without a key press (default 10), or when the **right key is held for 5 s**, the companion switches off display, backlight, WiFi and battery measurement and goes into deep sleep. This also applies during a running session – there are no notifications while asleep. If an event wakes the display, the countdown starts over.

On a long press it shows "SLEEPING – Release the key"; it only falls asleep once you let go.

**Switching on:** hold the right key for **5 s**. The display stays dark meanwhile; let go as soon as the start screen appears. A short press, say in your pocket, sends it straight back to sleep. It then reconnects to WiFi and N.I.N.A. (trying the last address found first). Reset or plugging in USB starts it as usual.

> [!NOTE]
> Even in deep sleep the T-Display board draws some current through its voltage regulator and USB-serial chip; the value hasn't been measured yet. Disconnect the battery for long storage.

### 🔋 Battery indicator

The T-Display measures the battery voltage through a voltage divider on GPIO34 (enabled via GPIO14). The header shows a battery icon, the **Info** page voltage and charge level:

- **Colour:** green above 40 %, yellow above 15 %, red below; cyan with USB connected.
- **Charge level:** estimated from a typical LiPo discharge curve (4.20 V = 100 %, 3.30 V = 0 %) and smoothed. It can fluctuate a little under load – the voltage is the more reliable value.
- **USB:** if the voltage is above a full cell, USB is connected – it then shows `USB` instead of a percentage.

## 🔭 The screens in detail

- **System status** – available **without a running sequence** too: connection state of camera, mount, guider, filter wheel and focuser, plus filter and camera temperature.
- **Session** – state (`ACTIVE`, `IDLE`, `FINISHED`), current target, the sequence step that is running right now (e.g. "Cool Camera"), frames and exposure time. After the end, the last target stays visible.
- **Camera** – name, actual and target temperature, and cooler power in percent.
- **Guiding** – connection, guider state (e.g. `Guiding`, `Stopped`) and total RMS in arcseconds. The RMS only shows while guiding – `0.00″` with guiding stopped would be misleading.
- **Filter wheel** – active filter.
- **Object** – target, altitude, azimuth, RA and Dec of the mount.
- **Info** – version, battery (voltage and charge), WiFi address, N.I.N.A. PC found, display timeout and deep sleep time.
- **Altitude** – curve ±4 hours around now; green marker for the current position, dashed yellow line for the meridian transit.

**Readability:** values and page titles use double font size. Longer texts (over 10 characters) appear small but complete up to 21 characters. Umlauts coming from N.I.N.A. are transliterated (ü → ue) because the display font has no UTF-8.

> [!CAUTION]
> The transit marker is **not a confirmed N.I.N.A. flip schedule**. A real flip marker would need additional configuration and sequence information from N.I.N.A.

## 🔒 Read-only by design

- The firmware uses nothing but `HTTP GET` – auto-discovery included.
- It writes nothing to N.I.N.A. and sends no API commands that change anything.
- Still, only run it on a trusted local network: depending on its configuration, the Advanced API may accept other clients too.

<details>
<summary><b>API endpoints used</b></summary>

- `/v2/api/version` (auto-discovery only)
- `/v2/api/equipment/camera/info`
- `/v2/api/equipment/mount/info`
- `/v2/api/equipment/guider/info`
- `/v2/api/equipment/filterwheel/info`
- `/v2/api/equipment/focuser/info`
- `/v2/api/sequence/state`

Documentation: [N.I.N.A. Advanced API](https://github.com/christian-photo/ninaAPI)
</details>

## 🚧 Limitations

- The parser follows the **Advanced API v2** format, checked against real responses (sequence tree, cooled camera, PHD2 guider). Other versions or plugins may differ; a missing field shows as `--`.
- The **frame counter** (e.g. `12/30`) reads the loop condition of the container holding the exposure. This part hasn't been checked against a real response yet; without a loop it stays at `--/--`.
- Very long sequences produce large JSON responses; they must fit into the ESP32's free RAM (about 270 KB).
- The altitude curve uses the RA/Dec currently reported by the mount, **not necessarily** the planned N.I.N.A. target. Without plausible coordinates no curve is drawn.
- Auto-discovery only searches its own /24 network (e.g. `192.168.1.x`).
- Status requests block briefly (connection timeout 1.5 s). If N.I.N.A. is unreachable, the remaining requests of that round are skipped.
- No online images or weather data.
- The battery charge is an estimate from the voltage, not coulomb counting. Whether it is charging or just on USB can't be told apart with the board's hardware.
- Runs on a LilyGO T-Display (`ESP32 Dev Module`, ESP32 core 3.3.12). Tested on the device: display, connection to N.I.N.A., battery indicator with and without USB, and display timeout. A live run through a whole night is still pending. Night mode, brightness levels and key gestures (v0.3) are tested on the device too, as is deep sleep: falling asleep and waking via the right key, and falling asleep automatically after 10 minutes. The English display texts have so far only been compiled and checked as mockups.

## 🗺️ Ideas for later

- [x] Match the fields against real Advanced API responses (sequence, camera, guider)
- [ ] Confirm the frame counter with a running loop
- [ ] Real flip marker from the N.I.N.A. settings
- [x] Battery indicator and display timeout (v0.2)
- [x] Night mode and brightness control (v0.3)
- [x] Deep sleep after inactivity or by key
- [x] Display texts in English and German (`NINA_LANGUAGE`)
- [ ] Check the English display texts on the device
- [ ] Measure and document battery runtime and deep-sleep current
- [ ] Asynchronous API client
- [x] Photos of the device in use
- [x] 3D-printable case ([`hardware/gehaeuse`](hardware/gehaeuse))
- [x] Re-measure the case at the USB end (socket, buttons)
- [x] Test-print the case – it fits
- [ ] Measure the remaining case dimensions (`FRONT_H`, `BACK_H`, `WIN_CX`, `BTN_H`)

## 🖼️ Regenerating the mockups

```bash
pip install pillow
python3 tools/render_mockups.py
```

The script reads the font from the installed Adafruit GFX Library and renders both languages: English to `docs/images/`, German to `docs/images/de/`.

The case renders, the turntable GIF and the drawing come straight from the STL files:

```bash
pip install numpy pillow
python3 tools/render_case.py
```

The Instagram reel and story slides are generated the same way, from the mockups, the case renders and the photo, without any screen recording:

```bash
pip install numpy pillow   # plus ffmpeg for the video
python3 tools/promo/make_reel.py    # tools/promo/out/reel.mp4 (1080 × 1920, ~28 s)
python3 tools/promo/make_story.py   # tools/promo/out/story/story_1-6.jpg
```

The output folder is not part of the repository.

## 📝 Changes

All changes are listed in the [CHANGELOG](CHANGELOG.md) (in German).

## 🙏 Credits

- **Author:** Kai Linde – [github.com/lindekai](https://github.com/lindekai)
- **Community:** Dark Matters Discord
- **Software:** [N.I.N.A.](https://nighttime-imaging.eu/) with the [Advanced API](https://github.com/christian-photo/ninaAPI), [Adafruit GFX](https://github.com/adafruit/Adafruit-GFX-Library) and [ST7789](https://github.com/adafruit/Adafruit-ST7735-Library), [ArduinoJson](https://arduinojson.org), [manifold3d](https://github.com/elalish/manifold) for the case

Questions, ideas or photos of your setup? Feel free to open an [issue](https://github.com/lindekai/NINA_Pocket_Companion/issues) – in English or German.

## 📄 License

[MIT](LICENSE) © 2026 Kai Linde

---

<p align="center"><sub>N.I.N.A. is an independent open-source project. This project is not officially affiliated with N.I.N.A. or LilyGO.</sub></p>
