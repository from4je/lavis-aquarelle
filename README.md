# Lavis Aquarelle

A collection of **9 paired Light & Dark abstract animated watercolor themes** (18 themes total) plus an interactive **`/lavis-studio`** customization skill for Antigravity.

Each theme pairs shader-generated organic watercolor washes with cold-press cotton-paper texture, capillary drying edges, and seamless 60 FPS GPU-composited upward motion—designed to frame Home and Chat views while keeping prose and syntax highlighting effortless to read.

![Lavis Aquarelle — 9 Animated Light & Dark Watercolor Themes](docs/preview-live.gif)

## In Action in Antigravity

| Dark Mode (`Lavis Aquarelle`) | Light Mode (`Lavis Aquarelle`) |
| :---: | :---: |
| ![Lavis Aquarelle Dark inside Antigravity](docs/in-action-dark.gif) | ![Lavis Aquarelle Light inside Antigravity](docs/in-action-light.gif) |

## Included Themes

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

Invoke `/lavis-studio` in Antigravity (or click any starter prompt chip) to customize your themes on the fly:

- **Flow speed & motion mode** — switch instantly between seamless upward `rise`, gentle downward `fall`, floating `breathe`, or `still` painting at any speed multiplier (`0.5x`–`3.0x`).
- **Chat readability intensity** — dial washes to `subtle`, `balanced`, or `vivid` independently on Home or Chat.
- **Paper grain texture** — switch between `smooth` (satin), `fine` (cold-press), or `rough` (pronounced cotton deckle).
- **Hue & saturation shifts** — tint any theme instantaneously with zero asset regeneration.
- **Custom Light & Dark palettes** — describe any mood or brand palette to generate a brand-new WCAG AA verified watercolor theme.

You can also run the bundled zero-dependency tuner directly from the terminal:

```bash
# Make chat washes calmer and slower while keeping Home lively
python3 scripts/tune_lavis.py --surface chat --intensity subtle --speed 1.2

# Switch Sakura to gentle breathing with rough cold-press paper
python3 scripts/tune_lavis.py --theme sakura --motion breathe --paper rough

# Reset all themes to default settings
python3 scripts/tune_lavis.py --reset
```

## Features

- **Seamless 60 FPS GPU animation** — vertically tileable watercolor washes and cotton-paper tooth glide smoothly with subtle parallax and zero seams.
- **Readable by design** — WCAG AA verified UI tokens and Prism syntax highlighting across all 18 themes.
- **Accessible** — automatically pauses animations when `prefers-reduced-motion: reduce` is enabled.
- **Self-contained** — pure local SVG assets (`<= 512 KiB` each), zero external requests, zero runtime scripts, and zero third-party dependencies for instant tuning.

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
