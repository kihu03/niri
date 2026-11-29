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
templates address colours per appearance (`colors.x.dark.hex`,
`colors.x.light.hex`), so the output does not depend on which appearance Noctalia
happens to be rendering in. `settings.json` names the pair as `{"light": …, "dark": …}` to cover layouts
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
- Chrome stays derived from the theme file's colours (no `colors` overrides). The result
  is coherent but the sidebar sits very close to the terminal tone; a `colors`
  override is the option if that step is ever wanted, not a planned step.
- Revert: delete the `[theme.templates.user.herdr-*]` entries from `herdr.toml`,
  delete both theme files, run `herdr-app do app.theme '{"name":"paper"}'` and
  `{"name":"ink"}` to restore the previous pick, and copy
  the newest `~/.config/herdr-app/settings.json.bak-*` back over `settings.json`
  (the backups are gitignored, so a fresh clone has none).

## Verification

Checked against herdr-app 0.1.18 with a generated dark/light pair:

- Re-rendering repaints the running app: overwriting a generated theme file
  repaints the window within ~2s with no `app.theme` call, so the hook exists
  only to move the pick.
- The pair is what the app reads: `settings.json` and the picker pick both hold
  `{"light": "noctalia-light", "dark": "noctalia-dark"}`, and one
  `templates-apply` repairs a pick left on other themes.
- A palette change carries through: setting a different wallpaper moves the
  generated `background`, and restoring the wallpaper restores it.
- Appearance switches go through Noctalia, not the portal. `noctalia msg
  theme-mode-set light|dark` re-renders the templates and flips the
  `org.freedesktop.appearance` portal itself, so the window and the Hermes skin
  inside it move together. A bare `gsettings color-scheme` flip moves the portal
  only: Herdr follows, the skin does not, and the TUI ends up drawing dark-skin
  text on the light background. That is a GNOME-apps setting, not how the mode is
  switched here, so nothing watches it.
- A render that emits a non-colour (an unrendered `{{ … }}`, a bad hex) is not
  merely skipped: herdr-app records the failure in `layout.error` and stops
  applying layouts until it restarts. Noctalia does not rewrite output whose
  content is unchanged, so fixing the theme file does not by itself retrigger the
  apply — restart the app, then re-run the checker, which fails while
  `layout.error` exists.

Limits of what these checks prove:

- Window pixels cannot separate the terminal theme from the Hermes skin: the TUI
  is full-screen and paints its own background from the same palette colour.
  `--shot` is therefore evidence that the window repainted, never a verdict. The
  pane terminal's own background was not measured separately, because a `sh`
  pane opened with `hc run --bg` never appeared as a visible pane.
- Render order inside Noctalia is taken from the documented `index` and
  `hook_async = false`, not from an observed failure: nothing here proves the
  dark entry renders before the hook runs.
- Known rough edge in light appearance: the diff added-line highlight keeps a
  dark background, so added text reads dark-on-dark.
