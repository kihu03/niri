# niri + Noctalia config backup

Versioned snapshot of my Wayland desktop config (niri window manager, Noctalia
bar/shell) from `cachyos-x8664`. Paths mirror `$HOME`, so restoring is a plain
copy.

## Contents

| Path | Source |
|---|---|
| `.config/niri/` | `~/.config/niri` — `config.kdl` + `cfg/*.kdl` fragments, with pre-edit `.bak` copies |
| `.config/noctalia/` | `~/.config/noctalia` — `config.toml`, `templates.toml`, `herdr.toml` (Herdr theme bridge) and `templates/herdr-theme-*.json` |
| `.config/herdr-app/settings.json` | `~/.config/herdr-app` — Herdr's look settings; its theme pair points at the Noctalia-generated files |
| `scripts/check-herdr-theme.py` | static check for the Herdr theme bridge (generated files, colours, picker pick) |
| `.local/state/noctalia/settings.toml` | `~/.local/state/noctalia` — the real Noctalia settings |
| `.local/share/noctalia/plugins/synthetic-usage/` | `~/.local/share/noctalia` — custom Luau bar widget |

## Deliberately excluded

Private or regenerable runtime state, also enforced in `.gitignore`:

- `notification_history.enc` — encrypted notification log
- `clipboard/`, `recently_used.json`
- `community-palettes/`, `community-templates/` — re-downloaded from the community repo
- plugin runtime data (cached SVG gauges)

## Restore

```fish
cp -r .config .local ~/
niri validate
noctalia msg templates-apply   # regenerates ~/.config/herdr-app/themes/noctalia-*.json
scripts/check-herdr-theme.py   # Herdr theme bridge sanity check
```

Then restart niri (`Mod+Shift+E` by default) or re-login.

## Updating the backup

```fish
rsync -a --delete ~/.config/niri/ ~/repos/niri/.config/niri/
rsync -a ~/.config/noctalia/ ~/repos/niri/.config/noctalia/
cp ~/.local/state/noctalia/settings.toml ~/repos/niri/.local/state/noctalia/
cd ~/repos/niri && git add -A && git commit -m "Update configs" && git push
```
