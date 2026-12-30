# HID Battery Tray
Configurable Windows system tray battery monitor for wireless mice over 2.4 GHz dongles or USB HID.

## Quick Start
py -3.13 -m pip install -r requirements.txt
py -3.13 .\tray_monitor.py --config .\devices\cosmic-byte-helios.json

## Add Another Mouse
1. Run py -3.13 .\tray_monitor.py --list-hid to find VID, PID, usage_page, and usage.
2. Capture packets with tools\webhid_sniffer.js in Chromium DevTools.
3. Copy devices\cosmic-byte-helios.json and update targets, commands, and percent_offset.

## Limitations
Bluetooth HID stacks often block vendor battery telemetry (for example, Cosmic Byte Helios strips the vendor HID channel on BT1/BT2).
