---
name: lavis-studio
description: >-
  Interactive watercolor theme studio for the Lavis Aquarelle plugin. Use when
  the user wants to customize Lavis Aquarelle wash speed, motion direction
  (rise, fall, breathe, still), chat background intensity, paper texture grain
  (smooth, fine, rough), shift hues, or generate a brand-new Light and Dark
  animated watercolor theme palette.
---

# Lavis Studio — Watercolor Theme Customization

This skill customizes existing **Lavis Aquarelle** themes instantaneously and
builds new paired Light & Dark animated watercolor themes with WCAG AA verified
contrast.

Locate the plugin root directory from this skill file's parent (`../../`), which
holds:
- `scripts/tune_lavis.py` — zero-dependency instant tuner (`< 0.1s`, Python stdlib only)
- `scripts/build_lavis_plugin.py` — single-core procedural watercolor shader generator (`numpy` + `Pillow`)
- `themes/*.json` and `assets/*.svg`

## Workflow 1 — Instant Tuning (Speed, Motion, Intensity, Paper, Hue)

Use `scripts/tune_lavis.py` whenever the user asks to adjust flow speed, change
direction, soften chat washes for reading, adjust paper tooth, or shift tint.
This requires **no third-party packages** and runs in under 0.1 seconds.

Available options:
- `--theme <slug|all>`: `aquarelle`, `sumie`, `botanique`, `cyanotype`, `crepuscule`, `sakura`, `boreal`, `carnet`, `alphabet`, or `all`
- `--mode <dark|light|both>` and `--surface <home|chat|both>`
- `--speed <float>`: `0.5` (meditative), `1.0` (gentle), `2.0` (default lively), `3.0` (dynamic)
- `--motion <rise|fall|breathe|still>`:
  - `rise`: seamless continuous upward flow (default)
  - `fall`: gentle downward cascade
  - `breathe`: slow floating respiration without vertical scroll
  - `still`: static watercolor painting
- `--intensity <subtle|balanced|vivid>` or `--opacity <0.10..1.00>`
- `--paper <smooth|fine|rough>`: satin smooth (`smooth`), cold-press fine (`fine`, default), pronounced deckle (`rough`)
- `--hue <deg>` (`-180..180`) and `--saturate <float>` (e.g. `0.85`..`1.30`)
- `--status`: inspect current cumulative settings on matching themes
- `--reset`: restore defaults (`speed=2.0`, `motion=rise`, `intensity=balanced`, `paper=fine`, `hue=0`, `saturate=1.0`)

Edits are cumulative: changing `--motion` preserves your existing `--speed`, and
changing `--hue` preserves your existing `--intensity`/`--opacity`.

Examples:

```bash
# Make all chat backgrounds quieter and slower while keeping Home lively
python3 <PLUGIN_ROOT>/scripts/tune_lavis.py --surface chat --intensity subtle --speed 1.2

# Switch Lavis Sakura to gentle breathing motion with rough cold-press paper
python3 <PLUGIN_ROOT>/scripts/tune_lavis.py --theme sakura --motion breathe --paper rough

# Shift Lavis Aquarelle night washes slightly warmer (+20 deg) and richer
python3 <PLUGIN_ROOT>/scripts/tune_lavis.py --theme aquarelle --mode dark --hue 20 --saturate 1.15

# Reset everything back to defaults
python3 <PLUGIN_ROOT>/scripts/tune_lavis.py --reset
```

If shifting hues significantly (`abs(hue) >= 25`), also check whether the user
wants matching UI accent updates (`seeds.primary`, `seeds.link`, `seeds.homeGlow`)
in `themes/lavis-<slug>-<nuit|jour>.json` while keeping WCAG AA contrast
(`>= 4.5:1` for body and primary controls, `>= 3:1` for accents and comments).

## Workflow 2 — Creating a New Paired Light & Dark Watercolor Palette

When the user asks for a brand-new mood, brand-color palette, or custom Light &
Dark watercolor theme:

1. **Optional live preview first:** If the palette direction is open-ended,
   render a compact inline HTML mood-board preview (using `generative_ui` if
   available) showing the proposed Dark and Light wash pigments, paper base, and
   UI accents so the user can approve or adjust before generating.
2. **Add the new collection** to `COLLECTIONS` in
   `<PLUGIN_ROOT>/scripts/build_lavis_plugin.py` with:
   - Unique lowercase `slug` and display `label` (never colliding with built-in
     labels like `Default`, `Dracula`, `Nord`, `Catppuccin`, etc.).
   - Paired `dark` (`id: lavis-<slug>-nuit`) and `light` (`id: lavis-<slug>-jour`)
     entries with complete `seeds`, `syntax`, `bg_grad`, and 4 `washes` RGB
     triplets `(inner, mid, edge, home_opacity, chat_opacity)`.
3. **Validate contrast and build (strictly 1 CPU core):**
   ```bash
   python3 <PLUGIN_ROOT>/scripts/build_lavis_plugin.py --check-only
   python3 <PLUGIN_ROOT>/scripts/build_lavis_plugin.py --collections <slug>
   ```
   The script enforces WCAG AA contrast across every token, caps CPU threads to
   1 core (`OMP_NUM_THREADS=1`), and keeps every generated SVG `<= 512 KiB` with
   seamless vertical `<pattern>` tiling and `prefers-reduced-motion` support.

## Applying & Switching Themes

Plugin edits reload automatically, and the active theme is never changed without
user action. After any edit, guide the user to:
1. Open the plugin page via `[Lavis Aquarelle](customization://<dir>)` (using
   the actual install directory `<dir>`) and click **Apply** on the updated
   theme card under **Themes**.
2. Switch presets or revert to `Default` anytime under
   **Settings > Appearance > Preset**.
