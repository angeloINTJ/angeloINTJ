# Ângelo Moisés Alves

**Embedded systems developer | RP2040 / RP2350**

Exploring low-level embedded systems, hardware acceleration and real-time firmware.

Focused on RP2040 PIO, DMA, multicore architectures, communication protocols and Arduino-compatible libraries.

Building open-source tools that get more out of affordable microcontrollers: a USB protocol analyzer, extra I2C buses and Ethernet on a Raspberry Pi Pico, and a cold-chain monitor with its own screen.

## SIMUT

[![Release](https://img.shields.io/github/v/release/angeloINTJ/simut?label=Release&color=1f6355&style=flat-square&labelColor=5f5b54)](https://github.com/angeloINTJ/simut/releases/latest)
[![CI](https://img.shields.io/github/actions/workflow/status/angeloINTJ/simut/build.yml?branch=main&label=CI&style=flat-square&labelColor=5f5b54)](https://github.com/angeloINTJ/simut/actions/workflows/build.yml)
[![Docs](https://img.shields.io/badge/Docs-GitHub_Pages-1f6355?style=flat-square&labelColor=5f5b54)](https://angelointj.github.io/simut/)
[![License: MIT](https://img.shields.io/badge/License-MIT-1f6355?style=flat-square&labelColor=5f5b54)](https://github.com/angeloINTJ/simut/blob/main/LICENSE)

**[SIMUT](https://github.com/angeloINTJ/simut)** (*Sistema Integrado de Monitoramento Universal e Telemetria*) is open-source monitoring and telemetry firmware for the Raspberry Pi Pico W and Pico 2 W. It reads up to 16 sensors, keeps their history on the device, raises alarms and keeps working with or without a network. It is built for the cold chain of laboratories, pharmacies, blood banks and vaccine storage.

<p>
  <img src="https://raw.githubusercontent.com/angeloINTJ/simut/main/docs/images/tft-tour.gif" alt="SIMUT's touch panel: live readings, history graphs, calendar and settings" width="49%">
  <img src="https://raw.githubusercontent.com/angeloINTJ/simut/main/docs/images/bench-assembly.jpg" alt="SIMUT on the test bench: a Pico W, the touch panel and the sensors on a breadboard" width="49%">
</p>

- **One source tree, three devices:** a 320×240 touch panel, a 16×2 LCD monitor and a battery logger that sleeps between readings (experimental).
- **Both cores at work:** Core 1 draws only the display; Core 0 runs the managers, the watchdog and the flash writes.
- **Access control:** 32 accounts with 13 permission bits, salted HMAC-SHA256, lockouts and optional HTTPS.
- **Integrations:** telemetry over HTTP(S) and MQTT(S), Home Assistant MQTT Discovery, a Prometheus endpoint and remote syslog (RFC 5424).
- **Signed over-the-air updates.** On the Pico 2 W the new image boots on trial from the other slot, and the old one comes back by itself if the new one does not confirm.
- **Its own board:** a KiCad design with a ready-to-fab package of Gerbers and drill files ([simut-pcb-v1.1](https://github.com/angeloINTJ/simut/releases/tag/simut-pcb-v1.1)).
- **Stable since v2.7.0** (September 2026), after an 8.18-hour soak with no reboot and 6 of 6 over-the-air updates with nothing lost.

Around the firmware:

| Project | What it is | Source |
|---|---|---|
| [simut-sdk](https://github.com/angeloINTJ/simut-sdk) | OpenAPI contract, local simulator and Java client for servers that talk to SIMUT devices, tested on a real Pico W and Pico 2 W | Public |
| SIMUT Pro | The proprietary edition of the firmware. Its signed images are published in [simut-pro-releases](https://github.com/angeloINTJ/simut-pro-releases) | Private |
| SIMUT-RX | Android app that turns the phone into a telemetry receiver: HTTP/1.1, an MQTT 3.1.1 broker, HL7 v2 over MLLP, UDP (syslog, statsd, SNMP traps) and WebSocket, written in TypeScript from the wire format. It also manages a fleet of devices, updates them over the air and flashes them over USB | Private |

## PIO libraries for the RP2040

Each one moves a protocol's timing from the CPU into a PIO state machine, keeps the Arduino API where there is one, and installs from the Arduino Library Manager.

| Library | What it does |
|---|---|
| [USBSnifferPIO_RP2040](https://github.com/angeloINTJ/USBSnifferPIO_RP2040) | Passive USB 1.1 sniffer at 1.5 and 12 Mbps. A 22-instruction PIO program recovers the bit clock, two chained DMA channels fill a ring with no gap, and both cores decode. No Full-Speed packet lost up to about 9,900 packets per second, checked against Wireshark on 2026-11-25. |
| [TwoWirePIO_RP2040](https://github.com/angeloINTJ/TwoWirePIO_RP2040) | I2C on any pair of GPIO pins, with the `Wire` API and DMA burst reads: more buses without a multiplexer. |
| [OneWirePIO_RP2040](https://github.com/angeloINTJ/OneWirePIO_RP2040) | 1-Wire and DS18B20 with every time slot in PIO: no bit-banging and no interrupts turned off, so Wi-Fi traffic does not disturb a reading. |
| [DHT22PIO_RP2040](https://github.com/angeloINTJ/DHT22PIO_RP2040) | DHT22, DHT21 and DHT11 without blocking, in 17 PIO instructions, allocated so they do not collide with the Pico W's Wi-Fi driver. |
| [BMx280PIO_RP2040](https://github.com/angeloINTJ/BMx280PIO_RP2040) | BMP280 and BME280 over PIO and DMA on any pair of pins. It tells the two chips apart by their ID and leaves `pio1` free for the Pico W's Wi-Fi. |
| [BuzzerPIO_RP2040](https://github.com/angeloINTJ/BuzzerPIO_RP2040) | Tones and melodies for passive buzzers without blocking the loop, with 32 volume levels through ultrasonic PWM. |
| [pico-enc28j60](https://github.com/angeloINTJ/pico-enc28j60) | ENC28J60 Ethernet as a network interface of lwIP in the arduino-pico core: DHCP, TCP, UDP, `WiFiClient` and `WebServer` over a cable. Built on Lukasz Janyst's [pico-enc28j60](https://github.com/ljanyst/pico-enc28j60). |

## Security research

For hardware audits on equipment you own or are authorized to test.

- [KeyloggerSniffer_PIO](https://github.com/angeloINTJ/KeyloggerSniffer_PIO): passive capture of a USB keyboard's HID reports in PIO, kept in a 1 MB circular flash log encrypted with XTEA-CTR, behind a password-protected serial console.
- [LanTestLogger](https://github.com/angeloINTJ/LanTestLogger): a Pico W that tests random and vendor MAC addresses against a Wi-Fi network and shows at which phase a block happens, from the scan to DHCP.

## Beyond microcontrollers

| Project | What it is | Source |
|---|---|---|
| [Sobreavisado](https://github.com/angeloINTJ/sobreavisado) | On-call phone rotation for a team, synced between colleagues through a private GitHub repository encrypted with AES-256-GCM. A PWA with an Android widget | Public |
| [ps4-torrent](https://github.com/angeloINTJ/ps4-torrent) | BitTorrent client for PS4 homebrew, with the protocol (BEP 3) written from scratch in C++17 | Public |
| [FotoGeometria](https://github.com/angeloINTJ/fotogeometria) | Corrects the geometry of wide-angle photos on the device's GPU, with WebGL2. **In development:** the structure and CI are in place, and the editor is next | Public |
| [Cipar](https://angelointj.github.io/cipar/) | Offline app for members of a workplace safety committee (CIPA): field notes, inspections and minutes, encrypted on the device | App public, source private |
| DiAIO | Task diary for the phone with audio, photo and video capture, transcription, local encryption and an Android widget. React Native | Private |
| VibeCelularPC | Android app and PTY/tmux server that drive a Linux development session from the phone, over USB, Wi-Fi or Tailscale | Private |
| CustomMonitorPC | Hardware telemetry for Linux (temperatures, fans, power, clocks), live over Server-Sent Events, with history in SQLite | Private |
| Wi-Fi Control Center | GTK4 and Libadwaita desktop app that manages an AR9271 USB Wi-Fi adapter on Linux | Private |
| llm-local | A local LLM (llama.cpp, Qwen3-Coder) that takes self-contained, testable coding tasks from Claude Code | Private |

## How I work

- **Numbers come from the bench.** The USB sniffer's capture rate was checked against Wireshark on 2026-11-25, and SIMUT left beta on an 8.18-hour soak and 6 of 6 over-the-air updates. Known issues are written down next to the features.
- **Tested on the host and on hardware.** Every SIMUT pull request runs 883 host test cases, 60 seconds of fuzzing and static analysis, and builds all eleven firmware images (v2.14.0, November 2026). Behaviour on hardware is verified on a bench.
- **Written for three languages.** SIMUT's README and the device itself come in English, Portuguese and Spanish.

## Tools

C and C++ on arduino-pico and the Pico SDK, PIO assembly, PlatformIO · Python · TypeScript (React Native, PWA, WebGL2) · Kotlin · Java · KiCad · GitHub Actions

Issues and pull requests are welcome in English, Portuguese or Spanish.
