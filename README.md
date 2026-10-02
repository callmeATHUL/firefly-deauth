# FIREFLY-DEAUTH

**FIREFLY-DEAUTH** is a Linux terminal UI for **authorized** wireless security workflows: switching interfaces to monitor mode, discovering access points, capturing WPA handshakes with coordinated deauthentication, and running offline cracking steps (Aircrack-ng and Hashcat).

## Description

The project ships two front ends:

- **Rich menu** (`main.py`) — numbered menu for the full “ultimate flow” pipeline.
- **Textual dashboard** (`textual_app.py`) — keyboard-driven UI for the same operations.

Captures and converted hashes are written under `~/firefly-captures/` by default.

## Features

| Area | What it does |
|------|----------------|
| **Interface** | Enable monitor mode, restore managed mode, tame NetworkManager / iwd where needed |
| **Discovery** | Scan for APs (e.g. 30s live scan) |
| **Capture** | Full attack session: capture with parallel deauth |
| **Verification** | Check that a handshake was captured |
| **Conversion** | Produce Hashcat `.hc22000` from captures (hcxtools / aircrack-ng helpers) |
| **Assets** | Download or manage wordlists |
| **Cracking** | Offline WPA cracking via **Aircrack-ng** (`.cap`) or **Hashcat** (`.hc22000`) |

## Requirements

- **OS:** Linux with wireless tools available (`iw`, `airmon-ng`, `airodump-ng`, `aireplay-ng`, etc.)
- **Python:** 3.10+
- **Python packages:** see `requirements.txt` (Rich, Textual for the TUI)
- **Optional / flow-specific:** `aircrack-ng`, `hcxtools` (or compatible conversion tools), `hashcat`, wordlists
- **Privileges:** **root** (e.g. `sudo`) for monitor mode and frame injection

Install system packages (examples):

```bash
# Arch Linux
sudo pacman -S iw python-rich aircrack-ng hcxdumptool hashcat

# Debian / Ubuntu
sudo apt-get install iw python3-rich aircrack-ng hcxdumptool hashcat
```

## Quick start

```bash
cd /path/to/firefly-wifi-sniffer
pip install -r requirements.txt   # or use a venv first

# Rich CLI (full menu)
sudo python3 main.py

# Textual UI
sudo python3 textual_app.py
```

## Version

Current release: **1.0.0** (see `utils.VERSION`).

## ⚠️ Disclaimer

This software is for **authorized security testing**, **lab use**, and **education** only. Unauthorized access to networks or devices is illegal. You are responsible for complying with all applicable laws and for obtaining written permission before testing any network you do not own.

## Repository

Upstream: [github.com/callmeATHUL/firefly-wifi-sniffer](https://github.com/callmeATHUL/firefly-wifi-sniffer)
