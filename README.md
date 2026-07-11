# Otolith

Windows utility that rotates trackpad input to match a physically rotated screen. Useful when you rotate your display 90°/180°/270° and the trackpad axes no longer align.

![Otolith Control Center](screenshot.png)

---

## What it does

When you rotate your screen (e.g. for drawing in portrait mode), your trackpad still sends movement in landscape coordinates. Otolith intercepts those movements and remaps them so the cursor moves the way your hand expects.

It also isolates the trackpad from other pointing devices (drawing tablets, external mice) so rotation only applies to the trackpad.

---

## Features

| UI Element | What it does |
|---|---|
| **Target Orientation** | Shows the current rotation target Otolith is compensating for |
| **Input Device** | Shows the hardware ID of the device actively moving the cursor (color-coded to identify the active input) |
| **Enable Trackpad Input Rotation** | Toggles the coordinate remapping on/off |
| **Rotate Screen alongside Trackpad** | When checked, changing the rotation target also physically rotates the display |
| **Target Device ID** | Shows the hardware ID of the locked trackpad, or `None (Auto-Heuristic)` if no lock is set |
| **Scan / Lock Trackpad** | Pin rotation to a specific trackpad (isolates drawing tablets or external mice) |
| **Clear Lock (Auto-Fallback)** | Clears the hardware lock and reverts to heuristic device detection |
| **0° / 90° / 180° / 270° buttons** | Manually sets target rotation (laid out as a physical direction cross) |
| **Hotkeys Active: Ctrl + Alt + Arrow Keys** | Quick hotkeys to change rotation target without opening the control panel |
| **Exit & Restore Defaults** | Exits the utility and restores screen rotation/input mapping to default |

Closing the window minimizes to the system tray. Double-click the tray icon to reopen.

---

## Requirements

- Windows 10/11
- Python 3.9+ (to run from source)

```
pip install pyinstaller   # only needed to build the EXE
```

---

## Run from source

```
python otolith.py
```

## Build EXE

```
pyinstaller Otolith.spec
```

Output is in `dist/Otolith.exe`.

---

## Notes

- Requires no elevated privileges.
- Config is saved to `otolith_config.txt` next to the EXE (or `%APPDATA%\Otolith\` if the EXE directory is read-only).
- Debug log: `otolith_debug.log` in the same location.
