---
name: lavis-studio
description: >-
  Interactive watercolor theme studio for the Lavis Aquarelle plugin. Use when
  the user wants to customize Lavis Aquarelle wash speed, motion direction
  (rise, fall, diagonal, parallax-4d, breathe, still), profiles (zen, focus,
  dynamic, gallery), ambient chroma breathing, chat/home background opacity,
  paper texture grain (smooth, fine, rough), shift hues, save/load presets, or
  generate a brand-new Light and Dark animated watercolor theme palette.
---

# Lavis Studio — Watercolor Theme Customization

This skill customizes existing **Lavis Aquarelle** themes instantaneously and
builds new paired Light & Dark animated watercolor themes with WCAG AA verified
contrast.

Locate the plugin root directory from this skill file's parent (`../../`), which
holds:
- `scripts/tune_lavis.py` — zero-dependency instant tuner (`< 0.1s`, Python stdlib only)
- `scripts/build_lavis_plugin.py` — single-core procedural XY-tileable watercolor generator (`numpy` + `Pillow`)
- `themes/*.json` and unified `assets/lavis-*.svg` (shared seamlessly by Home & Chat)

## Workflow 1 — Instant Tuning (Profiles, Motion, Speed, Chroma, Paper, Hue, Presets)

Use `scripts/tune_lavis.py` whenever the user asks to adjust flow speed, change
direction, apply a mood profile, soften Chat washes, toggle chromatic breathing,
adjust paper tooth, shift tint, or save/restore presets. It uses **Python stdlib
only** and runs in under 0.1 seconds.

Available options:
- `--theme <slug|all>`: `aquarelle`, `sumie`, `botanique`, `cyanotype`, `crepuscule`, `sakura`, `boreal`, `carnet`, `alphabet`, or `all`
- `--mode <dark|light|both>`
- `--profile <default|zen|focus|dynamic|gallery>`: one-command curated presets
- `--speed <float>`: `0.4` (meditative), `0.67` (default calm), `1.5` (lively), `2.5` (dynamic)
- `--motion <rise|fall|diagonal|parallax-4d|breathe|still>`:
  - `rise`: seamless continuous upward flow (default)
  - `fall`: gentle downward cascade
  - `diagonal`: smooth bottom-left to top-right drift
  - `parallax-4d`: 4-direction independent parallax across stationary cotton paper
  - `breathe`: slow floating respiration without vertical scroll
  - `still`: static watercolor painting
- `--chroma <on|off>`: subtle 56-second ambient hue/light breathing
- `--center-fade <0.0..1.0>`: progressive center transparency mask (`0.0` = full washes across center, `0.88` = default translucent reading corridor, `1.0` = bare cotton paper center)
- `--intensity <subtle|balanced|vivid>` or `--opacity <0.10..1.00>`
- `--home-opacity <0.10..1.00>` / `--chat-opacity <0.10..1.00>`: adjust Home or Chat surface opacity in `themes/*.json` independently while keeping the shared SVG transition smooth
- `--paper <smooth|fine|rough>`: satin smooth zero-grain (`smooth`), cold-press fine (`fine`, default), pronounced deckle (`rough`)
- `--hue <deg>` (`-180..180`) and `--saturate <float>` (e.g. `0.85`..`1.30`)
- `--save-preset <file>` / `--load-preset <file>`: portable JSON backup of user customizations
- `--status`: inspect current cumulative settings on matching themes
- `--reset`: restore defaults (`speed=0.67`, `motion=rise`, `chroma=off`, `intensity=balanced`, `paper=fine`, `hue=0`, `saturate=1.0`)

Edits are cumulative: changing `--motion` preserves your existing `--speed` and
`--chroma`, and changing `--hue` preserves your existing `--intensity`/`--opacity`.

Examples:

```bash
# Apply a calm focus preset and save it outside the plugin
python3 <PLUGIN_ROOT>/scripts/tune_lavis.py --profile focus --save-preset ~/.config/lavis-preset.json

# Switch Lavis Aquarelle to 4-direction parallax with rough cold-press paper
python3 <PLUGIN_ROOT>/scripts/tune_lavis.py --theme aquarelle --motion parallax-4d --paper rough

# Make chat washes calmer across all themes while keeping Home vivid
python3 <PLUGIN_ROOT>/scripts/tune_lavis.py --chat-opacity 0.45

# Inspect current state or reset everything back to defaults
python3 <PLUGIN_ROOT>/scripts/tune_lavis.py --status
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
   render a compact inline HTML mood-board preview showing the proposed Dark and
   Light wash pigments, paper base, and UI accents so the user can approve or
   adjust before generating.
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
   1 core (`OMP_NUM_THREADS=1`), and generates one unified XY-tileable responsive
   SVG (`<= 480 KiB`) per mode with stationary cotton paper, `prefers-contrast`,
   and `prefers-reduced-motion` support.

## Applying & Switching Themes

Plugin edits reload automatically, and the active theme is never changed without
user action. After any edit, guide the user to:
1. Open the plugin page via `[Lavis Aquarelle](customization://<dir>)` (using
   the actual install directory `<dir>`) and click **Apply** on the updated
   theme card under **Themes**.
2. Switch presets or revert to `Default` anytime under
   **Settings > Appearance > Preset**.
