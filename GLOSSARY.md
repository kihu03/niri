# Glossary

**theme file** — A single file Herdr reads for one appearance: `background`,
`foreground`, `selection`, `cursor` and a 16-colour `ansi` list. Herdr has one
theme file per appearance; it cannot hold light and dark in the same file.

**palette role** — A named colour in Noctalia's resolved palette
(`terminal_background`, `terminal_normal_red`, `primary`, …), addressable per
appearance as `<role>.dark.hex` or `<role>.light.hex`.

**derived chrome** — The sidebar, tab bar, pane border and status colours Herdr
computes from a theme file's colours. They are not written per app; they follow
the theme file automatically.

**picker pick** — The theme choice Herdr stores per layout in its own state.
It overrides both a layout's `theme` field and `settings.json`, and survives
restarts.

**generated file** — Any file Noctalia's template engine writes (including the
Herdr theme files). It is output, not config: it is regenerated whenever the
palette changes, left untouched when the rendered content is unchanged, and never
hand-edited.

**post_hook** — A shell command Noctalia runs after a template renders
successfully, even when the output did not change. Used here to move the picker
pick onto the freshly generated pair.

**appearance** — Light or dark. Herdr takes it from the system (portal
`color-scheme`) unless `appearance` is set in its settings; Noctalia switches it
with `noctalia msg theme-mode-set light|dark`, which also flips that portal.

**theme pair** — The two theme files Herdr is handed at once, one per appearance,
named together as `{"light": …, "dark": …}` in `settings.json` and in the picker
pick.

**ANSI palette** — The 16 colours terminals expose to programs through escape
codes. The Herdr theme file's `ansi` list is this palette.
