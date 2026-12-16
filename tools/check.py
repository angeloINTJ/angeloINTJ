#!/usr/bin/env python3
"""Check the profile README before it is pushed.

What it checks, and why:

  banner    assets/banner-*.svg are exactly what tools/build-banner.py
            generates from the Ângulo tokens and font (a generated file is
            never edited by hand).
  trace     the D+ and D- lines drawn in each banner decode back to a valid
            USB start-of-frame packet. The decoder below shares no code with
            the generator's encoder.
  rules     the README follows the Ângulo rules a machine can verify: no
            emoji, flat-square badges in token colors, alt text on every
            image, no hype words, no all-caps emphasis.
  links     every link and image answers 200 to a visitor who is not signed
            in. A link to a private repository is a 404 for that visitor,
            which is how one is caught.

Exit status: 0 everything passed; 1 at least one finding; 2 something could
not be checked (a refusal is not the same as a pass).

Usage:
    tools/check.py                 all checks
    tools/check.py --offline       skip the checks that need the network
    tools/check.py --root DIR      check another copy of the repository
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT_ANGULO = pathlib.Path.home() / "Documentos" / "simut-rx" / "design"
USER_AGENT = "Mozilla/5.0 (compatible; readme-link-check)"

# Words in capitals that are names, not emphasis. A new one has to be added
# here on purpose.
ACRONYMS = {
    "SIMUT", "RP2040", "RP2350", "PIO", "DMA", "USB", "LCD", "TFT", "HTTP",
    "HTTPS", "MQTT", "MQTTS", "HMAC", "SHA256", "OTA", "RFC", "SDK", "API",
    "CI", "MIT", "I2C", "DS18B20", "DHT22", "DHT21", "DHT11", "BMP280",
    "BME280", "ENC28J60", "DHCP", "TCP", "UDP", "GPIO", "HID", "XTEA", "CTR",
    "MAC", "PWA", "AES", "GCM", "PS4", "BEP", "CIPA", "GPU", "PTY", "GTK4",
    "AR9271", "LLM", "RX", "HL7", "MLLP", "SNMP", "PWM", "CPU", "MB", "PCB",
    "SOF", "SYNC", "CRC5", "EOP", "PID", "LED", "IDE", "AI", "ID", "OK",
    "FAQ", "URL", "JSON", "CSV", "SQL", "TLS", "SSE", "UI", "IO", "AP",
    "NRZI", "DIY", "RTC", "ADC", "SPI", "UART", "ISR", "RAM", "ROM", "A",
    "I", "PDF", "SVG", "PNG", "CAD", "GTK", "PR", "RP2", "README",
}

HYPE = (
    "revolucion", "revolution", "turbin", "supercharg", "unlock", "desbloque",
    "blazing", "game-chang", "cutting-edge", "world-class", "seamless",
    "next-gen", "state-of-the-art", "de ponta", "incrível", "amazing",
    "awesome", "passionate", "apaixonado", "ninja", "rockstar", "guru",
)

EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF"
    "\U00002B00-\U00002BFF\U0000FE0F\U00002190-\U000021FF\U00002300-\U000023FF]"
)


class Report:
    def __init__(self) -> None:
        self.findings: list[str] = []
        self.unchecked: list[str] = []

    def finding(self, text: str) -> None:
        self.findings.append(text)

    def refuse(self, text: str) -> None:
        self.unchecked.append(text)


# --------------------------------------------------------------------------
# banner
# --------------------------------------------------------------------------

def check_banner(root: pathlib.Path, angulo: pathlib.Path, report: Report) -> None:
    if not (angulo / "tokens.cor.json").exists():
        report.refuse(f"banner: the Ângulo tokens were not found in {angulo}")
        return
    # The generator of this checkout judges the files of the copy under test.
    result = subprocess.run(
        [sys.executable, str(HERE / "build-banner.py"), "--check",
         "--angulo", str(angulo), "--repo", str(root)],
        capture_output=True, text=True,
    )
    if result.returncode == 1:
        for line in result.stderr.strip().splitlines():
            report.finding(f"banner: {line}")
    elif result.returncode != 0:
        report.refuse(f"banner: the generator failed: {result.stderr.strip()[-300:]}")


# --------------------------------------------------------------------------
# trace: an independent decoder
# --------------------------------------------------------------------------

def path_levels(d: str) -> list[int]:
    """Sample a square-wave path once per bit time and return its levels
    (1 = the upper rail). The bit time is not taken from the generator: it is
    the shortest run in the path, which the alternating SYNC field provides."""
    tokens = re.findall(r"([MVH])([-\d. ]+)", d)
    x = y = start = None
    runs = []  # (x_from, x_to, y), one per stretch between two transitions
    for command, args in tokens:
        numbers = [float(n) for n in args.split()]
        if command == "M":
            x, y = numbers
            start = x
        elif command == "V":
            y = numbers[0]
        elif command == "H":
            if runs and runs[-1][2] == y:
                runs[-1] = (runs[-1][0], numbers[0], y)
            else:
                runs.append((x, numbers[0], y))
            x = numbers[0]
    rails = sorted({run[2] for run in runs})
    if len(rails) != 2:
        raise ValueError(f"expected two rails, found {rails}")
    upper = rails[0]
    bit = min(x_to - x_from for x_from, x_to, _ in runs)
    end = runs[-1][1]
    if bit <= 0 or (end - start) / bit > 1000:
        raise ValueError("the trace has a run too short to be a bit time")
    levels = []
    position = start + bit / 2
    while position < end:
        for x_from, x_to, y_value in runs:
            if x_from <= position < x_to:
                levels.append(1 if y_value == upper else 0)
                break
        position += bit
    return levels


def crc5_bitwise(bits: list[int]) -> list[int]:
    """CRC5 by polynomial long division, written apart from the generator's
    shift-register version."""
    generator = [1, 0, 0, 1, 0, 1]                    # x^5 + x^2 + 1
    work = list(bits) + [0] * 5
    for i in range(5):                                # preset to ones
        work[i] ^= 1
    for i in range(len(bits)):
        if work[i]:
            for j, g in enumerate(generator):
                work[i + j] ^= g
    return [b ^ 1 for b in work[-5:]]                 # inverted remainder


def check_trace(root: pathlib.Path, report: Report) -> None:
    for name in ("banner-light.svg", "banner-dark.svg"):
        target = root / "assets" / name
        if not target.exists():
            report.finding(f"trace: {name} is missing")
            continue
        svg = target.read_text(encoding="utf-8")
        lanes = re.findall(r'<path fill="none" stroke="[^"]+" stroke-width="2"[^>]* d="([^"]+)"', svg)
        if len(lanes) != 2:
            report.finding(f"trace: {name} should have two signal lanes, found {len(lanes)}")
            continue
        try:
            problem = decode_packet(lanes[0], lanes[1])
        except ValueError as error:
            problem = str(error)
        if problem:
            report.finding(f"trace: {name}: {problem}")


def decode_packet(d_plus_path: str, d_minus_path: str) -> str | None:
    plus = path_levels(d_plus_path)
    minus = path_levels(d_minus_path)
    count = min(len(plus), len(minus))
    states = []
    for p, m in zip(plus[:count], minus[:count]):
        states.append({(1, 0): "J", (0, 1): "K", (0, 0): "SE0"}.get((p, m), "SE1"))
    if "SE1" in states:
        return "both lines are high at the same time"
    first_k = states.index("K") if "K" in states else -1
    if first_k < 1 or set(states[:first_k]) != {"J"}:
        return "the bus is not idle (J) before the packet"
    try:
        end = states.index("SE0")
    except ValueError:
        return "no end-of-packet found"
    if states[end:end + 3] != ["SE0", "SE0", "J"]:
        return "the end-of-packet is not SE0, SE0, J"
    if set(states[end + 3:]) - {"J"}:
        return "the bus is not idle (J) after the packet"
    # NRZI: a change of state is a 0, no change is a 1.
    bits = []
    previous = "J"
    for state in states[first_k:end]:
        bits.append(0 if state != previous else 1)
        previous = state
    if len(bits) != 32:
        return f"expected 32 bits between idle and end-of-packet, found {len(bits)}"
    sync, pid, frame, crc = bits[:8], bits[8:16], bits[16:27], bits[27:]
    if sync != [0, 0, 0, 0, 0, 0, 0, 1]:
        return f"wrong SYNC: {sync}"
    pid_value = sum(b << i for i, b in enumerate(pid))
    if pid_value != 0xA5:
        return f"the PID is 0x{pid_value:02X}, not 0xA5 (SOF)"
    frame_value = sum(b << i for i, b in enumerate(frame))
    if frame_value != 1:
        return f"the frame number is {frame_value}, not 1"
    if crc != crc5_bitwise(frame):
        return f"the CRC5 {crc} does not match the frame number"
    return None


# --------------------------------------------------------------------------
# rules
# --------------------------------------------------------------------------

def check_rules(readme: str, angulo: pathlib.Path, report: Report) -> None:
    for number, line in enumerate(readme.splitlines(), 1):
        for match in EMOJI.finditer(line):
            report.finding(f"rules: line {number}: emoji or pictograph {match.group()!r}")
        lowered = line.lower()
        for word in HYPE:
            if word in lowered:
                report.finding(f"rules: line {number}: hype word {word!r}")

    tokens_file = angulo / "tokens.cor.json"
    allowed = None
    if tokens_file.exists():
        light = json.loads(tokens_file.read_text(encoding="utf-8"))["claro"]
        allowed = {
            "color": light["acento"]["valor"].lstrip("#"),
            "labelColor": light["tinta-2"]["valor"].lstrip("#"),
        }
    else:
        report.refuse(f"rules: badge colors not checked, no tokens in {angulo}")

    for url in re.findall(r"https://img\.shields\.io/[^\s\"')]+", readme):
        if "style=flat-square" not in url:
            report.finding(f"rules: badge without style=flat-square: {url}")
        if allowed:
            for key, value in allowed.items():
                for found in re.findall(rf"[?&]{key}=([0-9a-fA-F]+)", url):
                    if found.lower() != value.lower():
                        report.finding(
                            f"rules: badge {key}={found} is not the token value {value}: {url}"
                        )

    for tag in re.findall(r"<img\b[^>]*>", readme):
        if not re.search(r'\balt="[^"]+"', tag):
            report.finding(f"rules: image without alt text: {tag[:80]}")
    for alt, target in re.findall(r"!\[([^\]]*)\]\(([^)]+)\)", readme):
        if not alt.strip() and "img.shields.io" not in target:
            report.finding(f"rules: image without alt text: {target[:80]}")

    # All-caps emphasis: any all-caps word that is not a known name.
    prose = re.sub(r"`[^`]*`", " ", readme)                    # inline code
    prose = re.sub(r"<[^>]+>", " ", prose)                     # tags
    prose = re.sub(r"\]\([^)]*\)", "] ", prose)                # link targets
    prose = re.sub(r"https?://\S+", " ", prose)
    for word in sorted(set(re.findall(r"\b[A-Z][A-Z0-9]{1,}\b", prose))):
        if word not in ACRONYMS:
            report.finding(f"rules: all-caps word not in the list of names: {word}")


# --------------------------------------------------------------------------
# links
# --------------------------------------------------------------------------

def collect_links(readme: str) -> tuple[list[str], list[str]]:
    urls = set(re.findall(r"\]\((https?://[^)\s]+)\)", readme))
    urls |= set(re.findall(r'(?:href|src|srcset)="(https?://[^"\s]+)"', readme))
    relative = set(re.findall(r'(?:href|src|srcset)="(?!https?://|#|mailto:)([^"\s]+)"', readme))
    relative |= {t for t in re.findall(r"\]\((?!https?://|#|mailto:)([^)\s]+)\)", readme)}
    return sorted(urls), sorted(relative)


def fetch_status(url: str) -> int | str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            response.read(512)
            return response.status
    except urllib.error.HTTPError as error:
        return error.code
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return f"no answer ({error})"


def check_links(root: pathlib.Path, readme: str, offline: bool, report: Report) -> int:
    urls, relative = collect_links(readme)
    for path in relative:
        if not (root / path).is_file():
            report.finding(f"links: {path} does not exist in the repository")
    if offline:
        report.refuse(f"links: {len(urls)} remote links not checked (--offline)")
        return 0
    for url in urls:
        status = fetch_status(url)
        if status == 200:
            continue
        if status in (429, 403) or isinstance(status, str):
            report.refuse(f"links: could not check {url}: {status}")
        elif status == 404 and "github.com/angeloINTJ/" in url:
            report.finding(f"links: 404 for a visitor (private or missing repository): {url}")
        else:
            report.finding(f"links: {status}: {url}")
    return len(urls)


# --------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", type=pathlib.Path, default=HERE.parent)
    parser.add_argument("--angulo", type=pathlib.Path, default=DEFAULT_ANGULO)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()

    root = args.root.resolve()
    readme = (root / "README.md").read_text(encoding="utf-8")
    report = Report()

    check_banner(root, args.angulo, report)
    check_trace(root, report)
    check_rules(readme, args.angulo, report)
    checked = check_links(root, readme, args.offline, report)

    for line in report.findings:
        print(f"FINDING  {line}")
    for line in report.unchecked:
        print(f"UNCHECKED  {line}")
    print(
        f"{len(report.findings)} finding(s), {len(report.unchecked)} not checked, "
        f"{checked} remote link(s) answered"
    )
    if report.findings:
        return 1
    if report.unchecked:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
