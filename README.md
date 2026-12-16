<!-- The banner is generated: change tools/build-banner.py and run it. Before pushing, run tools/check.py. -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/banner-light.svg">
  <img src="assets/banner-light.svg" alt="Ângelo Moisés Alves" width="880">
</picture>

**Embedded firmware developer.** I work on the RP2040 and the RP2350: protocol timing in PIO state machines, DMA transfers, both cores at work, and devices that keep measuring with or without a network.

My main project is **[SIMUT](https://github.com/angeloINTJ/simut)**, open-source monitoring firmware for the cold chain. It reads its sensors and drives its buzzer through libraries I publish on their own. Seven of my libraries install from the Arduino Library Manager, among them a passive USB 1.1 sniffer.

## SIMUT

[![Release](https://img.shields.io/github/v/release/angeloINTJ/simut?label=Release&color=1f6355&style=flat-square&labelColor=5f5b54)](https://github.com/angeloINTJ/simut/releases/latest)
[![CI](https://img.shields.io/github/actions/workflow/status/angeloINTJ/simut/build.yml?branch=main&label=CI&style=flat-square&labelColor=5f5b54)](https://github.com/angeloINTJ/simut/actions/workflows/build.yml)
[![Docs](https://img.shields.io/badge/Docs-GitHub_Pages-1f6355?style=flat-square&labelColor=5f5b54)](https://angelointj.github.io/simut/)
[![License: MIT](https://img.shields.io/badge/License-MIT-1f6355?style=flat-square&labelColor=5f5b54)](https://github.com/angeloINTJ/simut/blob/main/LICENSE)

**[SIMUT](https://github.com/angeloINTJ/simut)** (*Sistema Integrado de Monitoramento Universal e Telemetria*) is monitoring and telemetry firmware for the Raspberry Pi Pico W and Pico 2 W. It reads up to 16 sensors, keeps their history on the device, raises alarms and keeps working with or without a network. It is aimed at the cold chain of laboratories, pharmacies, blood banks and vaccine storage. It is not a certified instrument: validate it against your own reference before relying on it for regulated storage.

<p>
  <img src="https://raw.githubusercontent.com/angeloINTJ/simut/v2.14.0/docs/images/tft-tour.gif" alt="SIMUT's touch panel: live readings, history graphs, calendar and settings" width="49%">
  <img src="https://raw.githubusercontent.com/angeloINTJ/simut/v2.14.0/docs/images/bench-assembly.jpg" alt="SIMUT on the test bench: a Pico W, the touch panel and the sensors on a breadboard" width="49%">
</p>

- **One source tree, three devices:** a 320×240 touch panel, a 16×2 LCD monitor and a battery logger that hibernates between readings (experimental).
- **Both cores at work:** Core 1 runs only the display; Core 0 runs everything else and is the only one that writes the flash.
- **Access control:** 32 accounts with 13 permission bits, salted HMAC-SHA256, lockouts and optional HTTPS.
- **Integrations:** telemetry over HTTP(S) and MQTT(S), Home Assistant MQTT Discovery, a Prometheus endpoint and remote syslog (RFC 5424).
- **Signed over-the-air updates.** On the Pico 2 W the new image boots on trial from the other slot, and the old one comes back by itself if the new one does not confirm. The Pico W has one slot, no rollback and an update that reformats its filesystem, so the web page takes a backup first.
- **Its own board:** a KiCad design with a ready-to-fab package of Gerbers and drill files ([simut-pcb-v1.1](https://github.com/angeloINTJ/simut/releases/tag/simut-pcb-v1.1)).
- **Out of beta since v2.7.0** (2026-09-22), on measurements: an 8.18-hour soak with no reboot and 6 of 6 over-the-air updates with nothing lost. The Pico W touch-panel image is the stable one; the LCD image and the Pico 2 W image are published and bench-tested.
- **Released in small steps:** 75 firmware releases between June and November 2026, 60 of them alphas and betas, with pull requests merged from four outside contributors.

Around the firmware:

| Project | What it is |
|---|---|
| [simut-sdk](https://github.com/angeloINTJ/simut-sdk) | OpenAPI contract, local simulator and Java client for servers that talk to SIMUT Pro devices, tested on a real Pico 2 W (2026-12-13, SDK 0.2.1) and a real Pico W (2026-12-12, SDK 0.2.0) |
| SIMUT Pro (private) | The proprietary edition of the firmware. Its signed images are published in [simut-pro-releases](https://github.com/angeloINTJ/simut-pro-releases), 20 releases from 2026-11-15 to 2026-12-13, and a device measures only with a license key issued for its board |
| SIMUT-RX (private) | Android app that turns the phone into a telemetry receiver: HTTP/1.1, an MQTT 3.1.1 broker, HL7 v2 over MLLP, UDP (syslog, statsd, SNMP traps) and WebSocket, written in TypeScript from the wire format. It also manages a fleet of SIMUT devices, updates them over the air and flashes them over USB |

## PIO libraries for the RP2040

Each one moves the timing of a protocol or a signal from the CPU into a PIO state machine, keeps the Arduino API where there is one, and installs from the Arduino Library Manager. SIMUT's published images are built on five of them; a sixth serves its Ethernet build, which runs on the bench and is not published.

[![Release](https://img.shields.io/github/v/release/angeloINTJ/USBSnifferPIO_RP2040?label=Release&color=1f6355&style=flat-square&labelColor=5f5b54)](https://github.com/angeloINTJ/USBSnifferPIO_RP2040/releases/latest)
[![CI](https://img.shields.io/github/actions/workflow/status/angeloINTJ/USBSnifferPIO_RP2040/build.yml?branch=main&label=CI&style=flat-square&labelColor=5f5b54)](https://github.com/angeloINTJ/USBSnifferPIO_RP2040/actions/workflows/build.yml)
[![Stars](https://img.shields.io/github/stars/angeloINTJ/USBSnifferPIO_RP2040?label=Stars&color=1f6355&style=flat-square&labelColor=5f5b54)](https://github.com/angeloINTJ/USBSnifferPIO_RP2040)

**[USBSnifferPIO_RP2040](https://github.com/angeloINTJ/USBSnifferPIO_RP2040)** is a passive USB 1.1 sniffer for Low-Speed and Full-Speed. A 22-instruction PIO program recovers the bit clock, two chained DMA channels fill a buffer ring with no gap, and one core or both decode. In dual-core mode at 200 MHz, the bench lost none of 183,913 Full-Speed packets, sent at rates from 10 to about 9,900 per second, checked against Wireshark on 2026-11-25. Two limits are open: on a bus that carries only SOF packets it decodes about two thirds of them, and single-core mode captures at most 80% of Full-Speed traffic.

| Library | What it does |
|---|---|
| [TwoWirePIO_RP2040](https://github.com/angeloINTJ/TwoWirePIO_RP2040) | I2C on any pair of GPIO pins, with the `Wire` API and DMA burst reads: extra buses with no multiplexer. `WirePIO` in the Library Manager. |
| [OneWirePIO_RP2040](https://github.com/angeloINTJ/OneWirePIO_RP2040) | 1-Wire and DS18B20 with reset, write and read timed by a PIO state machine instead of the CPU: no bit-banging and no interrupts turned off. |
| [DHT22PIO_RP2040](https://github.com/angeloINTJ/DHT22PIO_RP2040) | DHT22 read without blocking, in 17 PIO instructions. The state machine is claimed at run time, so it does not collide with the Pico W's Wi-Fi driver. The DHT21 speaks the same protocol and uses the same driver. A DHT11 driver is on `main` and not yet in a release. |
| [BMx280PIO_RP2040](https://github.com/angeloINTJ/BMx280PIO_RP2040) | BMP280 and BME280 over PIO and DMA on any pair of pins, with a bit-bang fallback. It tells the two chips apart by their ID; the hardware tests in its README are on a BMP280. |
| [BuzzerPIO_RP2040](https://github.com/angeloINTJ/BuzzerPIO_RP2040) | Tones and melodies for passive buzzers without blocking the loop, with 32 volume levels through ultrasonic PWM. |
| [pico-enc28j60](https://github.com/angeloINTJ/pico-enc28j60) | ENC28J60 Ethernet as a network interface of lwIP in the arduino-pico core: DHCP, TCP, UDP, `WiFiClient` and `WebServer` over a cable, with SPI on any pins through PIO. A fork of Lukasz Janyst's [pico-enc28j60](https://github.com/ljanyst/pico-enc28j60), whose driver and PIO program it builds on. `PicoENC28J60` in the Library Manager. |

## Security research

For audits of hardware you own or are authorized to test.

- [KeyloggerSniffer_PIO](https://github.com/angeloINTJ/KeyloggerSniffer_PIO): passive capture of a USB keyboard's HID reports, built on the sniffer above and kept in a 1 MB circular flash log encrypted with XTEA-CTR. Its serial console can be locked with a password.
- [LanTestLogger](https://github.com/angeloINTJ/LanTestLogger): a Pico W that tries random and vendor-profile MAC addresses against a Wi-Fi network and reports the phase where a block happens, from the scan to DHCP.

## Other projects

| Project | What it is |
|---|---|
| [Sobreavisado](https://github.com/angeloINTJ/sobreavisado) | On-call phone rotation for a team: a PWA with an Android widget. Colleagues share the schedule through a private GitHub repository, in a file encrypted with AES-256-GCM |
| [Cipar](https://angelointj.github.io/cipar/) | Offline PWA for members of a workplace safety committee (CIPA): field notes, colleagues' requests, inspections and meeting agendas, encrypted on the device. The app is public and its source is private |
| [ps4-torrent](https://github.com/angeloINTJ/ps4-torrent) | BitTorrent client for PS4 homebrew, with the protocol (BEP 3) written from scratch in C++17. Version 0.2 only downloads, from HTTP trackers |
| [FotoGeometria](https://github.com/angeloINTJ/fotogeometria) | Browser editor to correct the geometry of wide-angle photos on the device. **In development:** stage 0 of 8, with the structure, the gates and CI in place and the editor still to come |

<details>
<summary>Private repositories</summary>

| Project | What it is |
|---|---|
| DiAIO | Task diary for the phone: audio, photo and video capture, transcription of audio, optional local encryption and an Android widget. React Native |
| VibeCelularPC | Android app and PTY/tmux server that drive a Linux development session from the phone, over USB, Wi-Fi or Tailscale |
| CustomMonitorPC | Hardware telemetry for Linux (temperatures, fans, power, clocks), live over Server-Sent Events, with history in SQLite |
| Wi-Fi Control | GTK4 and Libadwaita desktop app that manages an AR9271 USB Wi-Fi adapter on Linux |
| llm-local | A local LLM (llama.cpp, Qwen3-Coder) that takes self-contained, testable coding tasks from Claude Code |

</details>

## How I work

- **Numbers come from the bench.** The USB sniffer's capture rate was checked against Wireshark on 2026-11-25, and SIMUT left beta on an 8.18-hour soak and 6 of 6 over-the-air updates (2026-09-22). Known limits are written down next to the features.
- **Tested on the host and on hardware.** Every SIMUT pull request runs 883 host test cases in 11 suites, 60 seconds of fuzzing and static analysis, and builds all eleven firmware images (v2.14.0, November 2026). Behaviour on hardware is verified on a bench, and each measurement is recorded with its date.
- **Written with an AI agent, under the same rules.** Most of my changes are written by an AI coding agent (Claude Code) in sessions I direct, and the commits say so: on 2026-12-16, 1,599 of the 2,658 commits on the default branches of my 15 public repositories that are not forks carried a `Co-Authored-By: Claude` line (2,261 of those commits are SIMUT's). The rules do not depend on who typed the change: in SIMUT, nine required checks must pass before it reaches `main`, and a fix comes with a test that fails without it.
- **Written for three languages.** SIMUT's README comes in English, Portuguese and Spanish, and so does the device.

## Tools

C and C++ on arduino-pico and the Pico SDK, PIO assembly, PlatformIO · Python · TypeScript and React Native · JavaScript · Kotlin · Java · KiCad · GitHub Actions

## Contact

Issues and discussions are welcome in English, Portuguese or Spanish, in the repository they concern.
