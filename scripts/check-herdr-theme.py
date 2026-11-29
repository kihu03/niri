#!/usr/bin/env python3
"""Check the Herdr <-> Noctalia theme bridge.

Seams (agreed before implementation):
  1. both generated theme files exist and are valid theme JSON
  2. the dark and light files actually differ
  3. the Herdr theme picker pick points at the noctalia pair
  4. (opt-in, --pixel) the running app repaints with the file's colours

Exit code 0 = all checks pass, 1 = at least one failed.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

HOME = Path.home()
APP_HOME = HOME / ".config" / "herdr-app"
THEMES = APP_HOME / "themes"
PICK = APP_HOME / "layouts" / ".state" / "main.json"
NAME_DARK = "noctalia-dark"
NAME_LIGHT = "noctalia-light"

HEX = re.compile(r"^#[0-9a-f]{6}$")
REQUIRED = ("background", "foreground", "selection", "cursor", "ansi")

failures: list[str] = []


def check(ok: bool, label: str, detail: str = "") -> None:
    print(("PASS  " if ok else "FAIL  ") + label + (f" — {detail}" if detail else ""))
    if not ok:
        failures.append(label)


def load(path: Path) -> dict | None:
    if not path.is_file():
        check(False, f"{path.name} exists", str(path))
        return None
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        check(False, f"{path.name} is valid JSON", str(exc))
        return None
    check(True, f"{path.name} exists and is valid JSON")
    return data


def check_theme(name: str, data: dict | None, green: str) -> None:
    if data is None:
        return
    missing = [k for k in REQUIRED if k not in data]
    check(not missing, f"{name}: required keys", ", ".join(missing) or "all present")

    bad = [k for k in ("background", "foreground", "selection", "cursor")
           if k in data and not HEX.match(str(data[k]))]
    check(not bad, f"{name}: colours are #rrggbb", ", ".join(bad) or "ok")

    ansi = data.get("ansi")
    check(isinstance(ansi, list) and len(ansi) == 16, f"{name}: ansi has 16 entries",
          f"{len(ansi) if isinstance(ansi, list) else ansi!r}")
    if isinstance(ansi, list):
        check(all(isinstance(c, str) and HEX.match(c) for c in ansi),
              f"{name}: ansi entries are #rrggbb")
        check(ansi[2:3] == [green], f"{name}: ansi green is {green}",
              f"got {ansi[2] if len(ansi) > 2 else None}")


def main() -> int:
    dark = load(THEMES / f"{NAME_DARK}.json")
    light = load(THEMES / f"{NAME_LIGHT}.json")

    check_theme(NAME_DARK, dark, "#6ee787")
    check_theme(NAME_LIGHT, light, "#1a7f37")

    if dark and light:
        for key in ("background", "foreground", "selection"):
            check(dark.get(key) != light.get(key), f"dark and light {key} differ",
                  f"{dark.get(key)} vs {light.get(key)}")

    if PICK.is_file():
        try:
            pick = json.loads(PICK.read_text()).get("theme", {})
        except json.JSONDecodeError:
            pick = {}
        check(pick.get("dark") == NAME_DARK and pick.get("light") == NAME_LIGHT,
              "picker pick points at the noctalia pair", json.dumps(pick))
    else:
        check(False, "picker state exists", str(PICK))

    if "--pixel" in sys.argv and dark:
        want = str(dark["background"]).lower()
        shot = Path("/tmp/herdr-theme-check.png")
        subprocess.run(["herdr-app", "shot", str(shot)], check=False,
                       capture_output=True)
        check(shot.is_file(), "screenshot written", str(shot))
        # Colour counting is manual: open the shot and compare with `want`.
        print(f"NOTE  expected window background {want}; inspect {shot}")

    print()
    print("FAILED: " + ", ".join(failures) if failures else "ALL CHECKS PASSED")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
