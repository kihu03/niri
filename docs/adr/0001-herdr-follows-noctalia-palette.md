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
  matches the Hermes skin so diffs read the same in both. Their bright slots are
  the same hues lightened 12 points (`#a3f0b2`/`#f6ddab`, `#24b24d`/`#d79000`):
  the palette's own bright green/yellow are washed-out aliases, and template
  expressions such as `{{ "#6ee787" | lighten 12 }}` render literally in this
  Noctalia version, so the values are precomputed.
- Chrome stays derived from the five colours (no `colors` overrides). The result
  is coherent but the sidebar sits very close to the terminal tone; a `colors`
  override is the option if that step is ever wanted, not a planned step.
- Revert: delete the `[theme.templates.user.herdr-*]` entries from `herdr.toml`,
  delete both theme files, run `herdr-app do app.theme '{"name":"paper"}'` and
  `{"name":"ink"}` to restore the previous pick, and copy
  `~/.config/herdr-app/settings.json.bak-20261129-170128` back over
  `settings.json` (the backups are gitignored, so a fresh clone has none).

## Verification (recorded 2026-11-29, herdr-app 0.1.18, palette m3-content)

- Appearance mirror: switching `noctalia msg theme-mode-set light`/`dark` flips
  the window exactly — dark `#131311` + chrome `#0d0d0c` (both 54.5%/32.1% of
  the window) becomes light `#fcf9f4` + chrome `#f0efe9` at the same shares,
  with no restart and no `app.theme` call in between. A `sh` pane opened with
  `hc run --bg` never appeared as a visible pane, so this measures the window
  (chrome plus the TUI's background), not an empty terminal's background.
- The Hermes TUI inside the pane does **not** follow: the skin bridge renders
  `colors.*.default` into `~/.hermes/skins/noctalia.yaml`, and Noctalia does not
  re-render templates when the appearance flips (mtime unchanged across a
  `prefer-light`/`prefer-dark` round trip). In light appearance the TUI therefore
  paints the dark skin's text `#e5e2dd` on the light background — contrast 1.23.
  Herdr follows; the agent TUI inside it does not.
- `--shot` only prints the window's top colours: in a full-screen TUI the
  window background is the TUI's own background, drawn from the same palette
  colour as the terminal theme, so pixels cannot separate "the terminal theme is
  right" from "the skin is right". It is evidence that the window repainted, and
  the file-level checks are what actually assert.
- Appearance switches go through Noctalia, not the portal: `noctalia msg
  theme-mode-set light` re-renders the templates (skin `#131311` → `#fcf9f4`,
  `ui_text` `#e5e2dd` → `#1c1c19`) and flips the portal, so Herdr and the Hermes
  TUI move together in one action. A bare portal flip (`gsettings color-scheme`)
  moves Herdr only and leaves the TUI on the old skin, contrast 1.23 — that is a
  GNOME-apps setting, not how the mode is switched here, so no watcher was built
  for it (one was written, tested and removed the same day).
- Known rough edge in light: diff added-line highlight keeps a dark background,
  so the added text reads dark-on-dark.
- A render that emits a non-colour (`{{ … }}` left literal) does not just skip:
  herdr-app writes `layouts/.state`-checked failures to `layout.error` and
  stops applying the layout until the app restarts. Noctalia skips rewriting
  output it has already written, so a fixed theme file does not by itself
  retrigger the apply — restart the app, then re-run the checker.
- Hot reload: writing `#FF00AA` into the generated `background` repainted the
  window within ~2s with **no** `app.theme` call (67.9% magenta pixels), then
  `noctalia msg templates-apply` restored `#131311`.
- Pick repair: `app.theme paper` + `app.theme ink` left the pick at
  `{"light": "paper", "dark": "ink"}`; one `templates-apply` put it back on the
  noctalia pair.
- Palette follow: `wallpaper-set` to a different image moved the generated
  `background` `#131311` → `#131318`, and setting the original image back
  returned it to `#131311`.
