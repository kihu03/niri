#!/usr/bin/env python3
"""Check the Herdr <-> Noctalia theme bridge.

Asserted:
  1. both generated theme files exist, parse, and carry the five named colours
     plus a 16-entry `ansi` list of #rrggbb values
  2. the four shared colours differ between the two files
  3. the normal and bright green/yellow slots hold the expected values
  4. settings.json and every layout's picker pick name the theme pair
  5. herdr-app has no latched layout failure (layout.error)

`--shot PATH` prints the running window's top colours. That is evidence, never a
verdict: in a full-screen TUI the window background is the TUI's own background,
drawn from the same palette colour as the terminal theme.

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
from typing import NamedTuple

CONFIG_HOME = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
APP_HOME = CONFIG_HOME / "herdr-app"
THEMES_DIR = APP_HOME / "themes"
PICKS_DIR = APP_HOME / "layouts" / ".state"
SETTINGS = APP_HOME / "settings.json"
LAYOUT_ERROR = APP_HOME / "layout.error"

HEX_COLOUR = re.compile(r"^#[0-9a-fA-F]{6}$")
SHARED_KEYS = ("background", "foreground", "selection", "cursor")
REQUIRED_KEYS = SHARED_KEYS + ("ansi",)
ANSI_SLOTS = 16

# ANSI slots. The palette aliases normal green/yellow onto other roles and has no
# true green, so both pairs are hardcoded: normal to match the Hermes skin, bright
# as those hues lightened 12 points (the palette's own bright green/yellow are
# washed-out aliases).
NORMAL_GREEN, NORMAL_YELLOW, BRIGHT_GREEN, BRIGHT_YELLOW = 2, 3, 10, 11


class ThemeFile(NamedTuple):
    """One generated theme file with the ANSI values it must hold."""

    name: str
    normal_green: str
    normal_yellow: str
    bright_green: str
    bright_yellow: str

    def expected_slots(self) -> tuple[tuple[int, str, str], ...]:
        return (
            (NORMAL_GREEN, self.normal_green, "normal green"),
            (NORMAL_YELLOW, self.normal_yellow, "normal yellow"),
            (BRIGHT_GREEN, self.bright_green, "bright green"),
            (BRIGHT_YELLOW, self.bright_yellow, "bright yellow"),
        )


# Dark first: its name is the pair's "dark" half in settings.json and the pick.
THEME_FILES = (
    ThemeFile("noctalia-dark", "#6ee787", "#f0c674", "#a3f0b2", "#f6ddab"),
    ThemeFile("noctalia-light", "#1a7f37", "#9a6700", "#24b24d", "#d79000"),
)

results: list[tuple[bool, str, str]] = []


def record(ok: bool, label: str, detail: str = "") -> None:
    """Print one check result and remember it for the exit status."""
    results.append((ok, label, detail))
    print(("PASS  " if ok else "FAIL  ") + label + (f" — {detail}" if detail else ""))


def load_json(path: Path, label: str) -> dict | None:
    """Read a JSON file, recording whether it exists and parses."""
    if not path.is_file():
        record(False, label, f"missing: {path}")
        return None
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        record(False, label, str(exc))
        return None
    record(True, label)
    return data


def check_theme(theme: ThemeFile, data: dict | None) -> None:
    if data is None:
        return
    missing = [k for k in REQUIRED_KEYS if k not in data]
    record(not missing, f"{theme.name}: required keys", ", ".join(missing) or "all present")

    bad = [k for k in SHARED_KEYS if k in data and not HEX_COLOUR.match(str(data[k]))]
    record(not bad, f"{theme.name}: colours are #rrggbb", ", ".join(bad) or "ok")

    ansi = data.get("ansi")
    if not isinstance(ansi, list) or len(ansi) != ANSI_SLOTS:
        record(False, f"{theme.name}: ansi has {ANSI_SLOTS} entries", repr(ansi))
        return
    record(True, f"{theme.name}: ansi has {ANSI_SLOTS} entries")
    record(all(isinstance(c, str) and HEX_COLOUR.match(c) for c in ansi),
           f"{theme.name}: ansi entries are #rrggbb")

    for slot, expected, label in theme.expected_slots():
        record(ansi[slot].upper() == expected.upper(),
               f"{theme.name}: ansi {label} is {expected}", f"got {ansi[slot]}")


def check_pair(label: str, pick: object) -> None:
    """A theme pair is a {light, dark} object naming both generated files."""
    if not isinstance(pick, dict):
        record(False, f"{label} is a theme pair", f"got {pick!r}")
        return
    expected = {"dark": THEME_FILES[0].name, "light": THEME_FILES[1].name}
    record(pick.get("dark") == expected["dark"] and pick.get("light") == expected["light"],
           f"{label} is the noctalia pair", json.dumps(pick))


def check_settings() -> None:
    settings = load_json(SETTINGS, "settings.json exists and is valid JSON")
    if settings is not None:
        check_pair("settings.json theme", settings.get("theme"))


def check_picks() -> None:
    """Every layout that carries a pick must be on the noctalia pair."""
    if not PICKS_DIR.is_dir():
        record(False, "picker state directory exists", str(PICKS_DIR))
        return
    picked = 0
    for state_file in sorted(PICKS_DIR.glob("*.json")):
        state = load_json(state_file, f"{state_file.stem}: state parses")
        if state is None or not state.get("theme"):
            continue
        picked += 1
        check_pair(f"{state_file.stem}: pick", state["theme"])
    record(picked > 0, "at least one layout carries a pick")


def check_layout_error() -> None:
    """herdr-app stops applying layouts after a bad theme until it restarts."""
    if not LAYOUT_ERROR.is_file():
        record(True, "no latched layout error")
        return
    lines = LAYOUT_ERROR.read_text().strip().splitlines()
    record(False, "no latched layout error",
           f"{lines[0] if lines else '(empty)'} — fix the theme, then restart herdr-app")


def report_shot(shot_path: Path) -> None:
    """Print the running window's dominant colours; evidence, not a verdict."""
    try:
        from PIL import Image
    except ImportError:
        print("SKIP  --shot needs Pillow (python-pillow)")
        return
    shot = subprocess.run(["herdr-app", "shot", str(shot_path)],
                          capture_output=True, text=True)
    if not shot_path.is_file():
        print(f"SKIP  screenshot failed: {shot.stderr.strip()[:120]}")
        return
    image = Image.open(shot_path).convert("RGB")
    raw = image.tobytes()
    counts = Counter(tuple(raw[i:i + 3]) for i in range(0, len(raw), 3))
    total = sum(counts.values())
    top = ", ".join(f"#{r:02x}{g:02x}{b:02x} {n / total * 100:.1f}%"
                    for (r, g, b), n in counts.most_common(4))
    print(f"SHOT  {shot_path} — {top}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Check the Herdr theme bridge.")
    parser.add_argument("--shot", metavar="PATH",
                        help="also screenshot the window and print its top colours")
    args = parser.parse_args()

    themes: dict[str, dict | None] = {}
    for theme in THEME_FILES:
        themes[theme.name] = load_json(THEMES_DIR / f"{theme.name}.json",
                                       f"{theme.name}.json exists and is valid JSON")
        check_theme(theme, themes[theme.name])

    dark, light = themes[THEME_FILES[0].name], themes[THEME_FILES[1].name]
    if dark and light:
        for key in SHARED_KEYS:
            if key not in dark or key not in light:
                continue  # a missing key is already a failure above
            record(dark[key] != light[key], f"dark and light {key} differ",
                   f"{dark[key]} vs {light[key]}")

    check_settings()
    check_picks()
    check_layout_error()

    if args.shot:
        report_shot(Path(args.shot))

    failed = [label for ok, label, _ in results if not ok]
    print()
    print("FAILED: " + ", ".join(failed) if failed else "ALL CHECKS PASSED")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
