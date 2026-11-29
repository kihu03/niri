# Herdr follows the Noctalia palette through user templates

## Context

Herdr's colours should follow the wallpaper-derived Noctalia palette the way
Hermes does, for both the app chrome and the terminals inside its panes. Herdr
themes come from two places: its own presets, or `themes/<name>.json` in its app
home. Its theme picker stores a per-layout pick that overrides both the layout
file's `theme` and `settings.json`, and its shipped layouts are replaced whole on
every start, so editing a layout file is not a stable place to set a theme.

## Decision

Bridge the palette with two Noctalia user templates, one per appearance, each
rendering a Herdr theme file (`noctalia-dark.json`, `noctalia-light.json`). The
templates address colours with an explicit mode (`colors.x.dark.hex`), so the
output does not depend on which palette mode happens to be active when the render
runs. `settings.json` names the pair as `{"light": …, "dark": …}` to cover layouts
without a pick, and the light entry's `post_hook` re-applies both halves through
`herdr-app do app.theme` so the picker pick follows the pair.

## Consequences

- Herdr re-reads `themes/*.json` on change: writing the file repaints the window
  within ~2s with no `app.theme` call. The hook therefore only exists to move the
  pick; without it a fresh machine would keep Herdr's own preset.
- Two files, not one: a theme file holds one appearance. `input_path_modes` only
  selects one input by the active mode and writes one output, so it cannot emit
  the pair.
- Green and yellow are hardcoded (`#6ee787`/`#f0c674` dark, `#1a7f37`/`#9a6700`
  light) because the palette aliases `terminal_normal_green` to `primary`. This
  matches the Hermes skin so diffs read the same in both.
- Chrome stays derived from the five colours (no `colors` overrides). The result
  is coherent but the sidebar sits very close to the terminal tone; adding a
  `colors` override is the intended next step if that step is wanted.
- Revert: delete the `[theme.templates.user.herdr-*]` entries from
  `herdr.toml`, delete both theme files, run `app.theme paper` and `app.theme ink`
  to restore the previous pick, and restore `settings.json` from its backup.
- Check the bridge with `scripts/check-herdr-theme.py` (static) plus a pixel test:
  write `#FF00AA` into a generated theme's `background`, screenshot, and count
  magenta pixels before restoring with `noctalia msg templates-apply`.
