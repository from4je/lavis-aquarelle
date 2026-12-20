# Lavis Aquarelle

A collection of **9 paired Light & Dark abstract animated watercolor themes** (18 themes total) plus an interactive **`/lavis-studio`** customization skill for Antigravity.

Each theme pairs seamless XY-tileable organic watercolor washes over **stationary cold-press cotton-paper texture** with **unified Home & Chat transitions**, responsive narrow-pane softening, and resolution-independent GPU animation at your monitor's full refresh rate (**60–240+ Hz**, **1080p / 1440p / 4K / ultrawide**).

## In Action in Antigravity

| Dark Mode (`Lavis Aquarelle`) | Light Mode (`Lavis Aquarelle`) |
| :---: | :---: |
| ![Lavis Aquarelle Dark inside Antigravity](docs/in-action-dark.gif) | ![Lavis Aquarelle Light inside Antigravity](docs/in-action-light.gif) |

## Included Themes

![Lavis Aquarelle — All 9 Light & Dark Watercolor Palettes](docs/preview.png)

Every preset ships with matching **Dark** and **Light** variants under one shared label:

| Preset | Dark Mode | Light Mode |
| :--- | :--- | :--- |
| **Lavis Aquarelle** | Prussian blue, cerulean, and cobalt washes on midnight indigo paper | Sunlit apricot, honey ochre, terracotta, and rose madder on warm cream paper |
| **Lavis Sumi-e** | Smoky sumi ink washes and kintsugi gold glazes on obsidian lacquer | Diluted carbon ink and warm amber-gold glazes on ivory washi paper |
| **Lavis Botanique** | Pine, misty emerald, celadon, and pale lichen on deep forest paper | Sage, eucalyptus, celadon, and warm clay washes on natural linen paper |
| **Lavis Cyanotype** | Abyssal Prussian blue and bioluminescent glacier-cyan currents | Authentic Prussian cyanotype washes with turquoise and warm cotton sand |
| **Lavis Crépuscule** | Amethyst, twilight indigo, dusty rose, and pale gold on aubergine paper | Wisteria, blush rose, horizon periwinkle, and honey gold on cream vellum |
| **Lavis Sakura** | Moonlit cherry blossom rose, indigo twilight, and pale sakura mist | Cherry blossom pink, peach petal, matcha leaf, and camellia on cream paper |
| **Lavis Boréal** | Arctic night with aurora emerald-mint, glacial cyan, and northern violet | Opalescent winter sky, frosted mint-celadon, and silver-ice mist |
| **Lavis Carnet** | Warm espresso umber, toasted amber, and sepia (zero blue light) | Antique travel-sketchbook parchment with roasted coffee-sepia and raw sienna |
| **Lavis Alphabet** | Cobalt blue, vermilion coral, ochre gold, and viridian on midnight slate | Primary cobalt, vermilion, sunlit ochre, and viridian on archival rag paper |

## Interactive Studio (`/lavis-studio`)

Invoke `/lavis-studio` in Antigravity (or click any starter prompt chip) to customize your themes instantaneously with zero dependencies:

- **6 seamless GPU motion modes** — `rise`, `fall`, `diagonal`, `parallax-4d` (4-direction parallax), `breathe`, or `still`, at any speed (`0.5x`–`3.0x`).
- **Curated quick profiles** — `default`, `zen`, `focus`, `dynamic`, or `gallery`.
- **Ambient chromatic breathing** — subtle 56-second light/hue drift (`--chroma on|off`).
- **Independent Home & Chat softness** — dial `--chat-opacity`, `--home-opacity`, `--intensity`, `--paper` (`smooth` / `fine` / `rough`), and `--hue` / `--saturate` cumulatively.
- **Portable presets** — save and reload your customizations across plugin updates (`--save-preset` / `--load-preset`).
- **Custom Light & Dark palettes** — describe any mood or brand palette to generate a new WCAG AA verified theme.

```bash
# Apply a calm meditative preset
python3 scripts/tune_lavis.py --profile zen

# Switch all themes to 4-direction parallax over stationary cotton paper
python3 scripts/tune_lavis.py --motion parallax-4d --speed 1.6

# Soften Chat wash opacity while keeping Home vivid, and save your preset
python3 scripts/tune_lavis.py --chat-opacity 0.45 --save-preset ~/.config/lavis-preset.json

# Inspect current settings or reset to defaults
python3 scripts/tune_lavis.py --status
python3 scripts/tune_lavis.py --reset
```

## Features

- **Smooth Home ↔ Chat continuity** — Home and Chat share the exact same unified SVG asset with gentler Chat surface opacity, eliminating jarring artwork jumps and halving plugin size.
- **Stationary cotton paper + zero-saveLayer 4K 144+ Hz GPU washes** — algebraically pre-composited `source-over` XY-tileable washes (zero `<mask>`, zero wash `<pattern>`, zero blend/opacity `saveLayer`s) glide seamlessly in any direction at native refresh rates (**60–240+ Hz**, **1080p / 1440p / 4K / 5K / ultrawide**, `~2.5×` faster Skia rasterization in 4K) with zero seams.
- **Responsive & accessible by design** — embedded SVG `@media` rules automatically soften washes on narrow/portrait chat panes (`max-width: 960px`), lower opacity for `prefers-contrast: more`, and pause motion for `prefers-reduced-motion: reduce`.
- **WCAG AA verified** — all 18 themes meet contrast targets across UI tokens and Prism syntax highlighting.
- **Self-contained** — 18 local SVG assets (`<= 480 KiB` each), zero external requests, zero runtime scripts, and stdlib-only instant tuning.

## Companion GNOME Desktop Edition

Want matching live GPU GLSL wallpapers (any resolution, 15–240 fps) and airy native-resolution static desktop backgrounds for Ubuntu / GNOME 48–50? Check out **[from4je/lavis-aquarelle-gnome](https://github.com/from4je/lavis-aquarelle-gnome)**.

## Installation

### From the Antigravity CLI

```bash
agy plugin install https://github.com/from4je/lavis-aquarelle
```

### Manual installation

Copy this directory into your global Antigravity plugins folder:

- **Linux / macOS:** `~/.gemini/config/plugins/lavis-aquarelle/`
- **Windows:** `%USERPROFILE%\.gemini\config\plugins\lavis-aquarelle\`

### Applying a theme

1. Open **Plugins > Installed > Lavis Aquarelle** and click **Apply** on any theme card under **Themes**.
2. Switch presets or revert to **Default** anytime under **Settings > Appearance > Preset**.

## License

MIT — see [LICENSE](LICENSE).
