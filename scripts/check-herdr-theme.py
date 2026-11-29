#!/usr/bin/env python3
"""Check the Herdr <-> Noctalia theme bridge.

Seams (agreed before implementation):
  1. both generated theme files exist and are valid theme JSON
  2. the dark and light files actually differ
  3. every Herdr layout that carries a theme pick points at the noctalia pair
  4. (--pixel) the running window paints the theme's background colour

Exit code 0 = all checks pass, 1 = at least one failed.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

CONFIG_HOME = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
APP_HOME = CONFIG_HOME / "herdr-app"
THEMES_DIR = APP_HOME / "themes"
PICKS_DIR = APP_HOME / "layouts" / ".state"

NAME_DARK = "noctalia-dark"
NAME_LIGHT = "noctalia-light"

HEX_COLOUR = re.compile(r"^#[0-9a-fA-F]{6}$")
REQUIRED_KEYS = ("background", "foreground", "selection", "cursor", "ansi")
COLOUR_KEYS = REQUIRED_KEYS[:4]
ANSI_GREEN, ANSI_YELLOW = 2, 3
# The palette aliases normal green/yellow onto other roles and has no true
# green, so those two slots are hardcoded to match the Hermes skin. The bright
# slots keep their palette values, which preserves the normal/bright step.
APPEARANCES = (
    (NAME_DARK, "#6ee787", "#f0c674"),
    (NAME_LIGHT, "#1a7f37", "#9a6700"),
)

results: list[tuple[bool, str, str]] = []


def record(ok: bool, label: str, detail: str = "") -> None:
    """Print one check result and remember it for the exit status."""
    results.append((ok, label, detail))
    print(("PASS  " if ok else "FAIL  ") + label + (f" — {detail}" if detail else ""))


def load_theme(path: Path) -> dict | None:
    """Read one generated theme file, recording whether it exists and parses."""
    if not path.is_file():
        record(False, f"{path.name} exists", str(path))
        return None
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        record(False, f"{path.name} is valid JSON", str(exc))
        return None
    record(True, f"{path.name} exists and is valid JSON")
    return data


def check_theme(name: str, data: dict | None, green: str, yellow: str) -> None:
    if data is None:
        return
    missing = [k for k in REQUIRED_KEYS if k not in data]
    record(not missing, f"{name}: required keys", ", ".join(missing) or "all present")

    bad = [k for k in COLOUR_KEYS if k in data and not HEX_COLOUR.match(str(data[k]))]
    record(not bad, f"{name}: colours are #rrggbb", ", ".join(bad) or "ok")

    ansi = data.get("ansi")
    if not isinstance(ansi, list) or len(ansi) != 16:
        record(False, f"{name}: ansi has 16 entries", repr(ansi))
        return
    record(True, f"{name}: ansi has 16 entries")
    record(all(isinstance(c, str) and HEX_COLOUR.match(c) for c in ansi),
           f"{name}: ansi entries are #rrggbb")
    for slot, expected, label in ((ANSI_GREEN, green, "green"), (ANSI_YELLOW, yellow, "yellow")):
        record(ansi[slot].upper() == expected.upper(),
               f"{name}: ansi {label} is {expected}", f"got {ansi[slot]}")


def check_picks() -> None:
    """Every layout that has a theme pick must be on the noctalia pair."""
    if not PICKS_DIR.is_dir():
        record(False, "picker state directory exists", str(PICKS_DIR))
        return
    picked = 0
    for state_file in sorted(PICKS_DIR.glob("*.json")):
        try:
            pick = json.loads(state_file.read_text()).get("theme")
        except json.JSONDecodeError as exc:
            record(False, f"{state_file.stem}: pick parses", str(exc))
            continue
        if not pick:
            continue
        picked += 1
        record(pick.get("dark") == NAME_DARK and pick.get("light") == NAME_LIGHT,
               f"{state_file.stem}: pick is the noctalia pair", json.dumps(pick))
    record(picked > 0, "at least one layout carries a pick")


def check_pixel(shot_path: Path, expected_background: str) -> None:
    """Prove the running window paints the generated background, not a preset."""
    try:
        from PIL import Image
    except ImportError:
        print("SKIP  --pixel needs Pillow (python-pillow)")
        return
    shot = subprocess.run(["herdr-app", "shot", str(shot_path)],
                          capture_output=True, text=True)
    if not shot_path.is_file():
        record(False, "screenshot written", shot.stderr.strip()[:120])
        return
    record(True, "screenshot written", str(shot_path))
    image = Image.open(shot_path).convert("RGB")
    raw = image.tobytes()
    counts = Counter(tuple(raw[i:i + 3]) for i in range(0, len(raw), 3))
    total = sum(counts.values())
    want = tuple(int(expected_background[i:i + 2], 16) for i in (1, 3, 5))
    share = counts.get(want, 0) / total * 100
    record(share >= 20, f"window background is {expected_background}",
           f"{share:.1f}% of pixels (needs 20%)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Check the Herdr theme bridge.")
    parser.add_argument("--pixel", action="store_true",
                        help="also screenshot the window and count background pixels")
    parser.add_argument("--shot", default="/tmp/herdr-theme-check.png",
                        help="where --pixel writes its screenshot")
    args = parser.parse_args()

    themes: dict[str, dict | None] = {}
    for name, green, yellow in APPEARANCES:
        themes[name] = load_theme(THEMES_DIR / f"{name}.json")
        check_theme(name, themes[name], green, yellow)

    dark, light = themes[NAME_DARK], themes[NAME_LIGHT]
    if dark and light:
        for key in COLOUR_KEYS[:3]:
            record(dark.get(key) != light.get(key), f"dark and light {key} differ",
                   f"{dark.get(key)} vs {light.get(key)}")

    check_picks()

    if args.pixel and dark:
        check_pixel(Path(args.shot), str(dark["background"]))

    failed = [label for ok, label, _ in results if not ok]
    print()
    print("FAILED: " + ", ".join(failed) if failed else "ALL CHECKS PASSED")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
