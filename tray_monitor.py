import argparse
import json
import sys
import threading
import time
from pathlib import Path
import hid
from PIL import Image, ImageDraw
import pystray

CACHE_FILE = Path(__file__).with_name(".last_battery.json")
def _pct_label(pct, charging, mode):
    data = json.loads(CACHE_FILE.read_text(encoding="utf-8")) if CACHE_FILE.exists() else {}
    if charging and pct == 100:
        last = data.get("pct")
        return (f"{last}%?" if last is not None else "CHG"), True, mode
    if not charging:
        CACHE_FILE.write_text(json.dumps({"pct": pct, "mode": mode}), encoding="utf-8")
    return f"{pct}%", charging, mode

def parse_hex(val):
    return int(val, 16) if isinstance(val, str) else int(val)

def make_icon(text: str) -> Image.Image:
    img = Image.new("RGBA", (64, 64), (24, 28, 36, 255))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle((4, 4, 60, 60), radius=12, outline=(255, 165, 0, 255), width=4)
    draw.text((10, 22), text[:4], fill=(255, 255, 255, 255))
    return img

def list_hid_devices():
    for info in hid.enumerate():
        if info.get("usage_page", 0) >= 0xFF00 or info.get("vendor_id") == 0xA8A5:
            print(
                f"VID=0x{info['vendor_id']:04X} PID=0x{info['product_id']:04X} "
                f"UP=0x{info['usage_page']:04X} U=0x{info['usage']:04X} "
                f"IF={info['interface_number']} PROD={info.get('product_string')}"
            )

def find_target(cfg: dict):
    up = parse_hex(cfg["usage_page"])
    usage = parse_hex(cfg["usage"])
    for t in cfg["targets"]:
        vid = parse_hex(t["vid"])
        pid = parse_hex(t["pid"])
        for info in hid.enumerate(vid, pid):
            if info.get("usage_page") == up and info.get("usage") == usage:
                return info["path"], t.get("mode", "HID")
    return None, None

def build_frame(cfg: dict, cmd: int) -> list[int]:
    size = int(cfg.get("report_size", 64))
    frame = [0x55, cmd] + [0x00] * (size - 2)
    if cfg.get("prepend_zero_report_id", True):
        return [0x00] + frame
    return frame

def read_battery(cfg: dict, debug: bool = False):
    path, mode = find_target(cfg)
    if not path:
        return "BT/OFF", False, None
    dev = hid.device()
    try:
        dev.open_path(path)
        dev.set_nonblocking(False)
        size = int(cfg.get("report_size", 64))
        hs = cfg.get("handshake_cmd")
        if hs:
            dev.write(build_frame(cfg, parse_hex(hs)))
            dev.read(size, timeout_ms=300)
            time.sleep(0.06)
        cmd = parse_hex(cfg["battery_cmd"])
        dev.write(build_frame(cfg, cmd))
        rx_flag = parse_hex(cfg.get("reply_flag", "0xAA"))
        pct_idx = int(cfg.get("percent_offset", 8))
        chg_idx = cfg.get("charging_offset")
        for _ in range(5):
            resp = dev.read(size, timeout_ms=400)
            if not resp:
                break
            if debug:
                print("RX:", " ".join(f"{b:02x}" for b in resp))
            if len(resp) > pct_idx and resp[0] == rx_flag and resp[1] == cmd:
                pct = resp[pct_idx]
                charging = bool(resp[chg_idx]) if chg_idx is not None and len(resp) > chg_idx else False
                if 0 <= pct <= 100:
                    return _pct_label(pct, charging, mode)
        return "SYNC", False, mode
    except Exception as exc:
        if debug:
            print("ERR:", exc)
        return "ERR", False, mode
    finally:
        try:
            dev.close()
        except Exception:
            pass

def main():
    parser = argparse.ArgumentParser(description="Configurable Windows HID battery tray monitor")
    parser.add_argument("--config", default="devices/cosmic-byte-helios.json")
    parser.add_argument("--list-hid", action="store_true")
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    if args.list_hid:
        list_hid_devices()
        return

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8-sig"))
    poll = int(cfg.get("poll_seconds", 30))
    name = cfg.get("name", "Mouse")
    label, charging, mode = read_battery(cfg, args.debug)
    title = f"{name} ({mode or 'BT'}): {label}" + (" Charging" if charging else "")
    icon = pystray.Icon("HIDBatteryTray", make_icon(label), title)

    def refresh(_=None):
        nonlocal label, charging, mode
        label, charging, mode = read_battery(cfg, args.debug)
        status = " Charging" if charging else ""
        icon.icon = make_icon(label)
        icon.title = f"{name} ({mode or 'BT'}): {label}{status}"

    def loop():
        while icon.visible:
            time.sleep(poll)
            refresh()

    icon.menu = pystray.Menu(
        pystray.MenuItem("Refresh Now", refresh),
        pystray.MenuItem("Quit", lambda _i: icon.stop()),
    )
    threading.Thread(target=loop, daemon=True).start()
    icon.run()

if __name__ == "__main__":
    main()

