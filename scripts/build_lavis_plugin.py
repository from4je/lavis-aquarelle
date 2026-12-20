#!/usr/bin/env python3
"""
Lavis Aquarelle — Procedural Antigravity Theme Generator (single-core)

Generates 9 paired Dark/Light Antigravity themes (18 JSON files under themes/)
with WCAG AA verified contrast and seamlessly rising 60 FPS GPU-composited HD
watercolor SVG wallpapers (<= 512 KiB each, supporting prefers-reduced-motion).

Usage:
  python3 scripts/build_lavis_plugin.py [--speed 2.0] [--force] [--check-only]
"""

import argparse
import base64
import io
import json
import math
import os
import time

# Strictly limit CPU usage to 1 core
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
os.environ["NUMEXPR_NUM_THREADS"] = "1"

import numpy as np
from PIL import Image

PLUGIN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THEMES_DIR = os.path.join(PLUGIN_DIR, "themes")
ASSETS_DIR = os.path.join(PLUGIN_DIR, "assets")


# ---------------------------------------------------------------------------
# WCAG Contrast Verification
# ---------------------------------------------------------------------------
def _rel_lum(hex_color):
    h = hex_color.lstrip("#")[:6]
    def lin(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(a, b):
    la, lb = _rel_lum(a), _rel_lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


# ---------------------------------------------------------------------------
# 9 Curated Theme Collections (18 themes: 9 Dark + 9 Light)
# ---------------------------------------------------------------------------
COLLECTIONS = [
    {
        "slug": "aquarelle",
        "label": "Lavis Aquarelle",
        "dark": {
            "id": "lavis-aquarelle-nuit",
            "asset_prefix": "nuit",  # preserves home-nuit.svg / chat-nuit.svg naming
            "bg_grad": ("#091020", "#0B111E", "#080E1A"),
            "seeds": {
                "background": "#0B111E", "foreground": "#E4ECF7",
                "primary": "#5DA9E9", "primaryForeground": "#081322", "codeForeground": "#8AD0F5",
                "sidebar": "#0E1626", "card": "#121C30", "homeGlow": "#3A86DB38",
                "border": "#6EA8DF26", "cardBorder": "#7AB4EB2E",
                "link": "#79C0FF", "success": "#5ED3B3", "warning": "#F0C674", "error": "#F28B8B",
                "sidebarStrong": "#090F1B", "cardStrong": "#16233C",
                "borderStrong": "#7EB8F04D", "cardBorderStrong": "#8BC2F559",
            },
            "syntax": {
                "comment": "#7A93B5", "punctuation": "#92A9C7", "property": "#7CC4FA",
                "deleted": "#F28B8B", "inserted": "#5ED3B3", "tag": "#6CB6FF",
                "constant": "#B5A3FA", "number": "#ECC580", "string": "#74D9CB",
                "attrName": "#9AD6F5", "builtin": "#67B8F8", "operator": "#9FB8D6",
                "variable": "#DCE8F8", "attrValue": "#74D9CB", "keyword": "#A79BF8",
                "function": "#6CC2F8", "className": "#8EE0DF", "regex": "#EBAD7C",
            },
            "washes": [
                ((0.18, 0.42, 0.88), (0.26, 0.52, 0.94), (0.12, 0.28, 0.72), 0.70, 0.32),
                ((0.16, 0.58, 0.88), (0.28, 0.68, 0.92), (0.10, 0.38, 0.70), 0.64, 0.30),
                ((0.30, 0.64, 0.98), (0.42, 0.74, 0.99), (0.18, 0.44, 0.84), 0.50, 0.26),
                ((0.24, 0.54, 0.96), (0.38, 0.70, 1.00), (0.14, 0.36, 0.80), 0.42, 0.25),
            ],
            "col_colors": ("#5DA9E9", "#3B7AD9", "#8CD0FA"),
            "seed_base": 310,
        },
        "light": {
            "id": "lavis-aquarelle-jour",
            "asset_prefix": "jour",  # preserves home-jour.svg / chat-jour.svg naming
            "bg_grad": ("#FCF7EF", "#FBF6EE", "#F8F1E5"),
            "seeds": {
                "background": "#FBF6EE", "foreground": "#2E2119",
                "primary": "#AE462B", "primaryForeground": "#FFFBF5", "codeForeground": "#963C25",
                "sidebar": "#F4ECE0", "card": "#FFFBF5", "homeGlow": "#E69B6238",
                "border": "#8F5B3C26", "cardBorder": "#9C64422E",
                "link": "#A64428", "success": "#367552", "warning": "#995E10", "error": "#B53838",
                "sidebarStrong": "#EFE3D2", "cardStrong": "#FFFDF9",
                "borderStrong": "#7D4B2E4D", "cardBorderStrong": "#8A533459",
            },
            "syntax": {
                "comment": "#7D6453", "punctuation": "#6E5545", "property": "#9B4228",
                "deleted": "#B53838", "inserted": "#367552", "tag": "#A6402F",
                "constant": "#874375", "number": "#995715", "string": "#3E6E46",
                "attrName": "#8E5218", "builtin": "#99442B", "operator": "#755440",
                "variable": "#3A291F", "attrValue": "#3E6E46", "keyword": "#94385A",
                "function": "#A14C1E", "className": "#784C26", "regex": "#873E63",
            },
            "washes": [
                ((0.96, 0.77, 0.52), (0.93, 0.65, 0.42), (0.81, 0.43, 0.24), 0.80, 0.50),
                ((0.97, 0.84, 0.52), (0.93, 0.72, 0.38), (0.80, 0.52, 0.19), 0.78, 0.50),
                ((0.92, 0.60, 0.46), (0.85, 0.45, 0.33), (0.66, 0.25, 0.18), 0.68, 0.40),
                ((0.95, 0.68, 0.66), (0.88, 0.52, 0.53), (0.72, 0.31, 0.36), 0.66, 0.40),
            ],
            "col_colors": ("#D46D4B", "#E0A84E", "#CC6B70"),
            "seed_base": 110,
        },
    },
    {
        "slug": "sumie",
        "label": "Lavis Sumi-e",
        "dark": {
            "id": "lavis-sumie-nuit",
            "asset_prefix": "sumie-nuit",
            "bg_grad": ("#0C0D10", "#0E0F12", "#0A0B0E"),
            "seeds": {
                "background": "#0E0F12", "foreground": "#EAE6DE",
                "primary": "#DEC074", "primaryForeground": "#17140D", "codeForeground": "#EBD396",
                "sidebar": "#121317", "card": "#17181E", "homeGlow": "#D9B6642E",
                "border": "#D6C5A024", "cardBorder": "#DFC8962C",
                "link": "#E8CC82", "success": "#7FC9A4", "warning": "#EBBF6A", "error": "#EB8A84",
                "sidebarStrong": "#0A0B0E", "cardStrong": "#1E2028",
                "borderStrong": "#DFC8964A", "cardBorderStrong": "#EAD4A456",
            },
            "syntax": {
                "comment": "#8E8A82", "punctuation": "#A8A298", "property": "#E2C887",
                "deleted": "#EB8A84", "inserted": "#7FC9A4", "tag": "#D9B670",
                "constant": "#D4B3D9", "number": "#E8BC76", "string": "#9ED1B5",
                "attrName": "#E5CF9B", "builtin": "#D9BD7E", "operator": "#B3ACA0",
                "variable": "#EAE5DC", "attrValue": "#9ED1B5", "keyword": "#E0A37E",
                "function": "#E8CA82", "className": "#C7D8D4", "regex": "#E3A088",
            },
            # Deep smoky ink slate washes + luminous kintsugi gold capillary veils
            "washes": [
                ((0.26, 0.28, 0.34), (0.36, 0.38, 0.44), (0.16, 0.17, 0.22), 0.72, 0.34),
                ((0.32, 0.34, 0.38), (0.44, 0.43, 0.46), (0.20, 0.21, 0.25), 0.64, 0.30),
                ((0.86, 0.70, 0.36), (0.94, 0.80, 0.46), (0.64, 0.48, 0.20), 0.42, 0.22),
                ((0.52, 0.50, 0.48), (0.72, 0.64, 0.44), (0.34, 0.32, 0.30), 0.36, 0.20),
            ],
            "col_colors": ("#DEC074", "#98969E", "#F0D899"),
            "seed_base": 510,
        },
        "light": {
            "id": "lavis-sumie-jour",
            "asset_prefix": "sumie-jour",
            "bg_grad": ("#FAF7F1", "#F8F5EE", "#F3EEE4"),
            "seeds": {
                "background": "#F8F5EE", "foreground": "#24211D",
                "primary": "#855E1A", "primaryForeground": "#FCF9F2", "codeForeground": "#734F14",
                "sidebar": "#F1ECE2", "card": "#FCF9F3", "homeGlow": "#C99F4C30",
                "border": "#5A504224", "cardBorder": "#695C4A2B",
                "link": "#7D5616", "success": "#336B50", "warning": "#8A5610", "error": "#A63A34",
                "sidebarStrong": "#EAE3D6", "cardStrong": "#FFFDF9",
                "borderStrong": "#4A41364A", "cardBorderStrong": "#594F4156",
            },
            "syntax": {
                "comment": "#756E64", "punctuation": "#635C52", "property": "#7E5618",
                "deleted": "#A63A34", "inserted": "#336B50", "tag": "#8C4730",
                "constant": "#6E4B78", "number": "#8A5612", "string": "#3B664C",
                "attrName": "#7C541B", "builtin": "#75511E", "operator": "#5F584E",
                "variable": "#2A2621", "attrValue": "#3B664C", "keyword": "#8A3E3E",
                "function": "#7F561A", "className": "#4A5966", "regex": "#7E4458",
            },
            # Diluted Japanese sumi ink grey-taupe washes + warm kintsugi amber-gold glazes
            "washes": [
                ((0.76, 0.74, 0.71), (0.64, 0.62, 0.60), (0.42, 0.40, 0.39), 0.74, 0.44),
                ((0.80, 0.78, 0.74), (0.68, 0.66, 0.64), (0.48, 0.46, 0.44), 0.68, 0.42),
                ((0.94, 0.80, 0.46), (0.87, 0.68, 0.30), (0.70, 0.48, 0.16), 0.66, 0.38),
                ((0.72, 0.70, 0.68), (0.58, 0.56, 0.55), (0.36, 0.35, 0.34), 0.52, 0.32),
            ],
            "col_colors": ("#B5862C", "#6E6A65", "#D4AA52"),
            "seed_base": 550,
        },
    },
    {
        "slug": "botanique",
        "label": "Lavis Botanique",
        "dark": {
            "id": "lavis-botanique-nuit",
            "asset_prefix": "botanique-nuit",
            "bg_grad": ("#091210", "#0B1412", "#08100E"),
            "seeds": {
                "background": "#0B1412", "foreground": "#E3EFEA",
                "primary": "#6AC9AD", "primaryForeground": "#091915", "codeForeground": "#92DFC7",
                "sidebar": "#0F1A17", "card": "#14221F", "homeGlow": "#48A88C36",
                "border": "#7CC9B024", "cardBorder": "#88D4BB2C",
                "link": "#7CD9BC", "success": "#6AD69A", "warning": "#E6C275", "error": "#EB8E8A",
                "sidebarStrong": "#09110F", "cardStrong": "#192B27",
                "borderStrong": "#82D1B84B", "cardBorderStrong": "#92DEC556",
            },
            "syntax": {
                "comment": "#76948A", "punctuation": "#8FAEA3", "property": "#7CD4B8",
                "deleted": "#EB8E8A", "inserted": "#6AD69A", "tag": "#68C7AA",
                "constant": "#C2B0E8", "number": "#E4C07A", "string": "#8ED69E",
                "attrName": "#9ADAC4", "builtin": "#6BC4B8", "operator": "#9CBAB0",
                "variable": "#DCEBE5", "attrValue": "#8ED69E", "keyword": "#9AD1A8",
                "function": "#72CEBA", "className": "#A8DEC4", "regex": "#E0AC82",
            },
            # Pine forest, misty emerald, celadon & pale golden lichen
            "washes": [
                ((0.14, 0.48, 0.40), (0.20, 0.60, 0.50), (0.08, 0.30, 0.25), 0.72, 0.34),
                ((0.20, 0.56, 0.54), (0.30, 0.68, 0.64), (0.12, 0.36, 0.36), 0.64, 0.30),
                ((0.36, 0.68, 0.52), (0.48, 0.78, 0.62), (0.20, 0.46, 0.34), 0.48, 0.26),
                ((0.66, 0.72, 0.46), (0.76, 0.80, 0.56), (0.44, 0.50, 0.28), 0.32, 0.20),
            ],
            "col_colors": ("#6AC9AD", "#3E8F76", "#B8C785"),
            "seed_base": 610,
        },
        "light": {
            "id": "lavis-botanique-jour",
            "asset_prefix": "botanique-jour",
            "bg_grad": ("#F6F7F1", "#F4F5EE", "#EEF0E6"),
            "seeds": {
                "background": "#F4F5EE", "foreground": "#1E2C27",
                "primary": "#2B6E59", "primaryForeground": "#F7FAF7", "codeForeground": "#235C4A",
                "sidebar": "#EBEEE4", "card": "#FAFCF7", "homeGlow": "#6CA38B34",
                "border": "#3D635424", "cardBorder": "#4873622B",
                "link": "#266551", "success": "#2B7047", "warning": "#915B13", "error": "#AD3D3D",
                "sidebarStrong": "#E3E8DB", "cardStrong": "#FFFFFF",
                "borderStrong": "#3254474A", "cardBorderStrong": "#3D635456",
            },
            "syntax": {
                "comment": "#62756C", "punctuation": "#54665E", "property": "#2A6B56",
                "deleted": "#AD3D3D", "inserted": "#2B7047", "tag": "#346E5A",
                "constant": "#734B78", "number": "#8E5718", "string": "#3C6E3E",
                "attrName": "#6E5A24", "builtin": "#28655E", "operator": "#52665D",
                "variable": "#22332D", "attrValue": "#3C6E3E", "keyword": "#7E4554",
                "function": "#276652", "className": "#5A5A2B", "regex": "#8A4D38",
            },
            # Soft sage, eucalyptus, celadon & warm clay-ochre washes on linen paper
            "washes": [
                ((0.64, 0.82, 0.72), (0.48, 0.72, 0.60), (0.28, 0.52, 0.42), 0.76, 0.48),
                ((0.72, 0.84, 0.70), (0.58, 0.74, 0.56), (0.38, 0.54, 0.36), 0.72, 0.46),
                ((0.88, 0.76, 0.58), (0.80, 0.64, 0.44), (0.62, 0.45, 0.28), 0.62, 0.38),
                ((0.62, 0.78, 0.78), (0.46, 0.66, 0.68), (0.28, 0.46, 0.50), 0.58, 0.36),
            ],
            "col_colors": ("#4F8F77", "#87A678", "#B88C5E"),
            "seed_base": 650,
        },
    },
    {
        "slug": "cyanotype",
        "label": "Lavis Cyanotype",
        "dark": {
            "id": "lavis-cyanotype-nuit",
            "asset_prefix": "cyanotype-nuit",
            "bg_grad": ("#061017", "#07131A", "#050E14"),
            "seeds": {
                "background": "#07131A", "foreground": "#E1F1F7",
                "primary": "#4CCEE0", "primaryForeground": "#061820", "codeForeground": "#82E2EE",
                "sidebar": "#0A1922", "card": "#0F222D", "homeGlow": "#2CA8C438",
                "border": "#62C2D926", "cardBorder": "#72CEE32E",
                "link": "#68DAF0", "success": "#5ED9AE", "warning": "#ECC674", "error": "#F08A8E",
                "sidebarStrong": "#061016", "cardStrong": "#132B38",
                "borderStrong": "#6CCCE04D", "cardBorderStrong": "#7CD8EC59",
            },
            "syntax": {
                "comment": "#7094A8", "punctuation": "#8BAEC2", "property": "#68D4EB",
                "deleted": "#F08A8E", "inserted": "#5ED9AE", "tag": "#5AC6EB",
                "constant": "#9EB5FA", "number": "#EAC67C", "string": "#6CE0C8",
                "attrName": "#8CE2F2", "builtin": "#54C4E6", "operator": "#94B8CC",
                "variable": "#DDF0F7", "attrValue": "#6CE0C8", "keyword": "#8CA6F8",
                "function": "#5CD0F0", "className": "#86EAE0", "regex": "#EAB180",
            },
            # Abyssal Prussian cyan, deep teal-lagoon & bioluminescent glacier mist
            "washes": [
                ((0.10, 0.44, 0.72), (0.14, 0.56, 0.84), (0.06, 0.28, 0.54), 0.74, 0.34),
                ((0.10, 0.62, 0.74), (0.18, 0.76, 0.86), (0.06, 0.42, 0.56), 0.66, 0.30),
                ((0.20, 0.74, 0.86), (0.34, 0.86, 0.94), (0.12, 0.52, 0.68), 0.48, 0.26),
                ((0.46, 0.84, 0.92), (0.62, 0.92, 0.98), (0.24, 0.62, 0.76), 0.34, 0.22),
            ],
            "col_colors": ("#4CCEE0", "#2282B0", "#8AE8F5"),
            "seed_base": 710,
        },
        "light": {
            "id": "lavis-cyanotype-jour",
            "asset_prefix": "cyanotype-jour",
            "bg_grad": ("#F9F6EE", "#F7F4EC", "#F1EDE2"),
            "seeds": {
                "background": "#F7F4EC", "foreground": "#172A3A",
                "primary": "#1B5780", "primaryForeground": "#F7FBFF", "codeForeground": "#164B70",
                "sidebar": "#EFECE3", "card": "#FCFBF7", "homeGlow": "#3B80B034",
                "border": "#2B5B7D24", "cardBorder": "#34688C2B",
                "link": "#17527A", "success": "#296E57", "warning": "#945B12", "error": "#B03942",
                "sidebarStrong": "#E7E3D8", "cardStrong": "#FFFFFF",
                "borderStrong": "#224B694A", "cardBorderStrong": "#2B5B7D56",
            },
            "syntax": {
                "comment": "#5F7485", "punctuation": "#4F6475", "property": "#1B5780",
                "deleted": "#B03942", "inserted": "#296E57", "tag": "#1F5D87",
                "constant": "#66468C", "number": "#8F5614", "string": "#266B62",
                "attrName": "#2B627A", "builtin": "#18537A", "operator": "#4E6678",
                "variable": "#1B3042", "attrValue": "#266B62", "keyword": "#3E4B94",
                "function": "#195D82", "className": "#216670", "regex": "#8E4B3A",
            },
            # Authentic Prussian cyanotype print washes + pale turquoise & warm cotton sand
            "washes": [
                ((0.46, 0.68, 0.86), (0.30, 0.54, 0.78), (0.14, 0.34, 0.58), 0.76, 0.46),
                ((0.52, 0.78, 0.84), (0.36, 0.66, 0.76), (0.18, 0.46, 0.58), 0.72, 0.44),
                ((0.60, 0.74, 0.88), (0.42, 0.60, 0.80), (0.22, 0.38, 0.62), 0.60, 0.36),
                ((0.92, 0.82, 0.62), (0.84, 0.70, 0.46), (0.68, 0.52, 0.28), 0.54, 0.34),
            ],
            "col_colors": ("#2C6B99", "#4694A8", "#C4A062"),
            "seed_base": 750,
        },
    },
    {
        "slug": "crepuscule",
        "label": "Lavis Crépuscule",
        "dark": {
            "id": "lavis-crepuscule-nuit",
            "asset_prefix": "crepuscule-nuit",
            "bg_grad": ("#100B18", "#120D1B", "#0D0914"),
            "seeds": {
                "background": "#120D1B", "foreground": "#EDE6F7",
                "primary": "#BA9AF2", "primaryForeground": "#160D24", "codeForeground": "#D3BCFA",
                "sidebar": "#171122", "card": "#1E162D", "homeGlow": "#8C62D43A",
                "border": "#B090E626", "cardBorder": "#BC9EF02E",
                "link": "#C9AEFA", "success": "#6AD4B4", "warning": "#F0C475", "error": "#F28BA4",
                "sidebarStrong": "#0E0A16", "cardStrong": "#251C38",
                "borderStrong": "#BA9CF04D", "cardBorderStrong": "#C8ACFA59",
            },
            "syntax": {
                "comment": "#8E7FA8", "punctuation": "#A698BF", "property": "#C4A6FA",
                "deleted": "#F28BA4", "inserted": "#6AD4B4", "tag": "#B898F5",
                "constant": "#E6A8D4", "number": "#F0C47C", "string": "#8ED9C6",
                "attrName": "#D6BEFA", "builtin": "#B496F2", "operator": "#B3A4CC",
                "variable": "#EAE3F5", "attrValue": "#8ED9C6", "keyword": "#E89EC4",
                "function": "#BFA4FA", "className": "#A6C8FA", "regex": "#EDB48A",
            },
            # Amethyst, midnight indigo, dusty rose-magenta & warm twilight honey mist
            "washes": [
                ((0.46, 0.28, 0.82), (0.58, 0.38, 0.90), (0.30, 0.16, 0.62), 0.72, 0.34),
                ((0.28, 0.36, 0.84), (0.38, 0.48, 0.92), (0.16, 0.22, 0.64), 0.64, 0.30),
                ((0.76, 0.36, 0.60), (0.86, 0.48, 0.70), (0.56, 0.20, 0.42), 0.50, 0.26),
                ((0.88, 0.68, 0.42), (0.95, 0.78, 0.52), (0.68, 0.46, 0.22), 0.34, 0.20),
            ],
            "col_colors": ("#BA9AF2", "#D97AA8", "#E8B974"),
            "seed_base": 810,
        },
        "light": {
            "id": "lavis-crepuscule-jour",
            "asset_prefix": "crepuscule-jour",
            "bg_grad": ("#FBF5F7", "#F9F3F5", "#F3EBF0"),
            "seeds": {
                "background": "#F9F3F5", "foreground": "#2B1F33",
                "primary": "#6C429E", "primaryForeground": "#FDF9FF", "codeForeground": "#5C368A",
                "sidebar": "#F2E9EE", "card": "#FFFBFD", "homeGlow": "#A67BD434",
                "border": "#6E489424", "cardBorder": "#7A52A32B",
                "link": "#643B94", "success": "#337055", "warning": "#965A13", "error": "#B23754",
                "sidebarStrong": "#EAE0E6", "cardStrong": "#FFFFFF",
                "borderStrong": "#5E3B824A", "cardBorderStrong": "#6C449456",
            },
            "syntax": {
                "comment": "#7A6785", "punctuation": "#6A5775", "property": "#6C429E",
                "deleted": "#B23754", "inserted": "#337055", "tag": "#7D3E8A",
                "constant": "#8C3E6B", "number": "#945716", "string": "#386E52",
                "attrName": "#764A94", "builtin": "#634096", "operator": "#6B5878",
                "variable": "#31233B", "attrValue": "#386E52", "keyword": "#993B62",
                "function": "#56499E", "className": "#47598F", "regex": "#8F485E",
            },
            # Soft wisteria, dusty rose blush, horizon periwinkle & golden honey
            "washes": [
                ((0.76, 0.66, 0.90), (0.64, 0.52, 0.84), (0.44, 0.30, 0.66), 0.74, 0.46),
                ((0.92, 0.70, 0.78), (0.84, 0.54, 0.66), (0.66, 0.32, 0.48), 0.72, 0.46),
                ((0.68, 0.76, 0.92), (0.52, 0.64, 0.84), (0.34, 0.44, 0.68), 0.62, 0.38),
                ((0.95, 0.82, 0.56), (0.88, 0.70, 0.40), (0.74, 0.52, 0.22), 0.58, 0.36),
            ],
            "col_colors": ("#8A63BA", "#CC7294", "#D9A452"),
            "seed_base": 850,
        },
    },
    {
        "slug": "sakura",
        "label": "Lavis Sakura",
        "dark": {
            "id": "lavis-sakura-nuit",
            "asset_prefix": "sakura-nuit",
            "bg_grad": ("#0F0C17", "#110E1A", "#0C0914"),
            "seeds": {
                "background": "#110E1A", "foreground": "#F2E9EF",
                "primary": "#EEA6BF", "primaryForeground": "#1E0E17", "codeForeground": "#F7C4D6",
                "sidebar": "#161221", "card": "#1C172B", "homeGlow": "#E084A638",
                "border": "#E5A0BA26", "cardBorder": "#EEAEC62E",
                "link": "#F4B4CB", "success": "#74D4B0", "warning": "#F0C578", "error": "#F28A96",
                "sidebarStrong": "#0D0A15", "cardStrong": "#241D36",
                "borderStrong": "#EEAEC64D", "cardBorderStrong": "#F5BED259",
            },
            "syntax": {
                "comment": "#968196", "punctuation": "#B09AB0", "property": "#F2B0C7",
                "deleted": "#F28A96", "inserted": "#74D4B0", "tag": "#EB9AB8",
                "constant": "#C6A8FA", "number": "#F0C582", "string": "#8ED9BE",
                "attrName": "#F7C4D4", "builtin": "#E6A0C4", "operator": "#BAA4BA",
                "variable": "#EFE5EC", "attrValue": "#8ED9BE", "keyword": "#F09CC0",
                "function": "#D4AEFA", "className": "#A6D6C8", "regex": "#F0B490",
            },
            # Moonlit cherry blossom pink, pale sakura mist, twilight indigo & tea leaf shadow
            "washes": [
                ((0.88, 0.44, 0.62), (0.94, 0.58, 0.72), (0.64, 0.24, 0.42), 0.66, 0.30),
                ((0.28, 0.34, 0.80), (0.40, 0.44, 0.88), (0.16, 0.20, 0.58), 0.64, 0.30),
                ((0.94, 0.66, 0.76), (0.98, 0.78, 0.85), (0.72, 0.40, 0.54), 0.44, 0.24),
                ((0.28, 0.64, 0.52), (0.40, 0.76, 0.64), (0.16, 0.42, 0.34), 0.34, 0.20),
            ],
            "col_colors": ("#EEA6BF", "#8E7AD6", "#74C4A6"),
            "seed_base": 910,
        },
        "light": {
            "id": "lavis-sakura-jour",
            "asset_prefix": "sakura-jour",
            "bg_grad": ("#FEF7F8", "#FCF5F6", "#F7ECEF"),
            "seeds": {
                "background": "#FCF5F6", "foreground": "#2D1E26",
                "primary": "#A33A5F", "primaryForeground": "#FFF8FA", "codeForeground": "#8E3152",
                "sidebar": "#F5EAED", "card": "#FFFBFD", "homeGlow": "#EB96B038",
                "border": "#8F4E6624", "cardBorder": "#9E58722B",
                "link": "#9B365A", "success": "#316F52", "warning": "#965B12", "error": "#B5364B",
                "sidebarStrong": "#EDE0E4", "cardStrong": "#FFFFFF",
                "borderStrong": "#7A40564A", "cardBorderStrong": "#8A496156",
            },
            "syntax": {
                "comment": "#826673", "punctuation": "#705663", "property": "#9A395B",
                "deleted": "#B5364B", "inserted": "#316F52", "tag": "#A63D5C",
                "constant": "#78448C", "number": "#965618", "string": "#346D4E",
                "attrName": "#8C4D26", "builtin": "#8F3B64", "operator": "#735664",
                "variable": "#33222B", "attrValue": "#346D4E", "keyword": "#9E3660",
                "function": "#6B458F", "className": "#3A6B5C", "regex": "#944658",
            },
            # Cherry blossom pink, peach petal, delicate matcha leaf & camellia rose on cream paper
            "washes": [
                ((0.96, 0.72, 0.80), (0.91, 0.58, 0.70), (0.76, 0.36, 0.52), 0.76, 0.46),
                ((0.97, 0.78, 0.68), (0.93, 0.66, 0.56), (0.78, 0.44, 0.38), 0.70, 0.44),
                ((0.70, 0.84, 0.70), (0.54, 0.74, 0.56), (0.34, 0.54, 0.38), 0.58, 0.36),
                ((0.92, 0.60, 0.70), (0.84, 0.46, 0.58), (0.66, 0.26, 0.40), 0.56, 0.36),
            ],
            "col_colors": ("#DF7E9E", "#7CA880", "#E89B82"),
            "seed_base": 950,
        },
    },
    {
        "slug": "boreal",
        "label": "Lavis Boréal",
        "dark": {
            "id": "lavis-boreal-nuit",
            "asset_prefix": "boreal-nuit",
            "bg_grad": ("#060E16", "#07111A", "#050C13"),
            "seeds": {
                "background": "#07111A", "foreground": "#E2F2F5",
                "primary": "#4CE0B8", "primaryForeground": "#041A16", "codeForeground": "#80EED2",
                "sidebar": "#0A1722", "card": "#0E1F2E", "homeGlow": "#2EC49E38",
                "border": "#58C9B826", "cardBorder": "#68D4C42E",
                "link": "#66E6CA", "success": "#5CE0A4", "warning": "#EBC674", "error": "#F08B92",
                "sidebarStrong": "#060F17", "cardStrong": "#13293B",
                "borderStrong": "#66D4C24D", "cardBorderStrong": "#78E0CE59",
            },
            "syntax": {
                "comment": "#6D91A3", "punctuation": "#88ABBD", "property": "#62DFC4",
                "deleted": "#F08B92", "inserted": "#5CE0A4", "tag": "#5AD4E8",
                "constant": "#AE9EF8", "number": "#ECC67C", "string": "#74E6B8",
                "attrName": "#86E6DF", "builtin": "#54CEE6", "operator": "#92B4C7",
                "variable": "#DFF0F5", "attrValue": "#74E6B8", "keyword": "#9A9CF8",
                "function": "#5CD6EE", "className": "#78ECE0", "regex": "#EAB282",
            },
            # Aurora emerald-mint, glacial turquoise, arctic cobalt & northern twilight violet
            "washes": [
                ((0.14, 0.76, 0.58), (0.24, 0.86, 0.68), (0.06, 0.48, 0.38), 0.66, 0.30),
                ((0.14, 0.64, 0.86), (0.24, 0.76, 0.94), (0.08, 0.40, 0.62), 0.64, 0.30),
                ((0.24, 0.42, 0.88), (0.36, 0.54, 0.96), (0.12, 0.24, 0.64), 0.54, 0.26),
                ((0.48, 0.40, 0.88), (0.60, 0.52, 0.96), (0.28, 0.22, 0.64), 0.38, 0.22),
            ],
            "col_colors": ("#4CE0B8", "#48B8E8", "#8A82E8"),
            "seed_base": 1010,
        },
        "light": {
            "id": "lavis-boreal-jour",
            "asset_prefix": "boreal-jour",
            "bg_grad": ("#F5F9FA", "#F2F6F8", "#EAF1F4"),
            "seeds": {
                "background": "#F2F6F8", "foreground": "#182933",
                "primary": "#186473", "primaryForeground": "#F5FCFF", "codeForeground": "#145766",
                "sidebar": "#E9F0F3", "card": "#FAFDFF", "homeGlow": "#5EB0BF34",
                "border": "#2E647324", "cardBorder": "#3872822B",
                "link": "#165D6C", "success": "#246F55", "warning": "#915B12", "error": "#B03B44",
                "sidebarStrong": "#E0EAEE", "cardStrong": "#FFFFFF",
                "borderStrong": "#2452614A", "cardBorderStrong": "#2E647356",
            },
            "syntax": {
                "comment": "#5C7380", "punctuation": "#4D6370", "property": "#186473",
                "deleted": "#B03B44", "inserted": "#246F55", "tag": "#1F6180",
                "constant": "#5C4794", "number": "#8C5614", "string": "#236D59",
                "attrName": "#286175", "builtin": "#185D78", "operator": "#4B6573",
                "variable": "#1B2E38", "attrValue": "#236D59", "keyword": "#4C4B99",
                "function": "#195D82", "className": "#1E6B6B", "regex": "#8A4B4E",
            },
            # Glacial sky, frosted mint-celadon, opalescent periwinkle & polar ice mist
            "washes": [
                ((0.56, 0.78, 0.90), (0.38, 0.66, 0.84), (0.20, 0.44, 0.64), 0.74, 0.46),
                ((0.54, 0.84, 0.78), (0.38, 0.74, 0.68), (0.18, 0.52, 0.48), 0.72, 0.44),
                ((0.68, 0.74, 0.92), (0.52, 0.60, 0.84), (0.32, 0.38, 0.66), 0.60, 0.36),
                ((0.64, 0.84, 0.88), (0.48, 0.74, 0.80), (0.28, 0.54, 0.62), 0.54, 0.34),
            ],
            "col_colors": ("#3898A8", "#4BB59E", "#6C7EC9"),
            "seed_base": 1050,
        },
    },
    {
        "slug": "carnet",
        "label": "Lavis Carnet",
        "dark": {
            "id": "lavis-carnet-nuit",
            "asset_prefix": "carnet-nuit",
            "bg_grad": ("#130E0A", "#15100C", "#100C09"),
            "seeds": {
                "background": "#15100C", "foreground": "#EFE6DA",
                "primary": "#E5B267", "primaryForeground": "#1E140B", "codeForeground": "#F0CA8E",
                "sidebar": "#1A140F", "card": "#211913", "homeGlow": "#D4954636",
                "border": "#D9B28226", "cardBorder": "#E3BE902E",
                "link": "#F0C078", "success": "#8EC98A", "warning": "#F0BD68", "error": "#EB8A7A",
                "sidebarStrong": "#100C09", "cardStrong": "#2B2119",
                "borderStrong": "#E3BE904D", "cardBorderStrong": "#ECCBA059",
            },
            "syntax": {
                "comment": "#9C8672", "punctuation": "#B59F8A", "property": "#E8BA76",
                "deleted": "#EB8A7A", "inserted": "#8EC98A", "tag": "#E0A46C",
                "constant": "#D9A8B8", "number": "#F0C478", "string": "#A8CC8E",
                "attrName": "#ECC78C", "builtin": "#DFAD72", "operator": "#BDA690",
                "variable": "#EFE5D8", "attrValue": "#A8CC8E", "keyword": "#E69878",
                "function": "#ECC07A", "className": "#D4C496", "regex": "#E3A07C",
            },
            # Warm espresso umber, toasted amber-gold, sepia-bronze & soft candlelight (zero blue light!)
            "washes": [
                ((0.64, 0.38, 0.20), (0.76, 0.48, 0.26), (0.42, 0.22, 0.10), 0.72, 0.34),
                ((0.84, 0.58, 0.26), (0.92, 0.68, 0.34), (0.58, 0.36, 0.12), 0.64, 0.30),
                ((0.72, 0.48, 0.32), (0.84, 0.58, 0.40), (0.48, 0.28, 0.16), 0.50, 0.26),
                ((0.90, 0.74, 0.48), (0.96, 0.82, 0.58), (0.66, 0.48, 0.26), 0.34, 0.20),
            ],
            "col_colors": ("#E5B267", "#B87A4B", "#F0D09B"),
            "seed_base": 1110,
        },
        "light": {
            "id": "lavis-carnet-jour",
            "asset_prefix": "carnet-jour",
            "bg_grad": ("#F9F3E8", "#F7F0E4", "#F0E7D7"),
            "seeds": {
                "background": "#F7F0E4", "foreground": "#2B1E15",
                "primary": "#7D4822", "primaryForeground": "#FDF7EE", "codeForeground": "#6E3E1B",
                "sidebar": "#EFE6D8", "card": "#FCF8F0", "homeGlow": "#C9925434",
                "border": "#6E4A2E24", "cardBorder": "#7D55362B",
                "link": "#75431F", "success": "#3A6E47", "warning": "#8F5710", "error": "#A83B32",
                "sidebarStrong": "#E7DCCB", "cardStrong": "#FFFDF8",
                "borderStrong": "#593B244A", "cardBorderStrong": "#69462B56",
            },
            "syntax": {
                "comment": "#7D6754", "punctuation": "#6B5644", "property": "#7D4822",
                "deleted": "#A83B32", "inserted": "#3A6E47", "tag": "#8C4828",
                "constant": "#784966", "number": "#8C5414", "string": "#446B3E",
                "attrName": "#80501E", "builtin": "#7A4726", "operator": "#69523F",
                "variable": "#302218", "attrValue": "#446B3E", "keyword": "#8F3D3D",
                "function": "#824D1D", "className": "#66542B", "regex": "#82454A",
            },
            # Roasted coffee-sepia, raw sienna ochre, burnt umber & antique parchment wash
            "washes": [
                ((0.82, 0.66, 0.50), (0.70, 0.52, 0.36), (0.48, 0.32, 0.20), 0.76, 0.46),
                ((0.90, 0.74, 0.48), (0.82, 0.62, 0.34), (0.64, 0.44, 0.18), 0.72, 0.44),
                ((0.76, 0.54, 0.38), (0.62, 0.40, 0.26), (0.42, 0.24, 0.14), 0.60, 0.36),
                ((0.88, 0.78, 0.62), (0.78, 0.64, 0.46), (0.58, 0.44, 0.28), 0.56, 0.34),
            ],
            "col_colors": ("#A66E42", "#C99654", "#7D5030"),
            "seed_base": 1150,
        },
    },
    {
        "slug": "alphabet",
        "label": "Lavis Alphabet",
        "dark": {
            "id": "lavis-alphabet-nuit",
            "asset_prefix": "alphabet-nuit",
            "bg_grad": ("#0C0F15", "#0E1117", "#0A0D12"),
            "seeds": {
                "background": "#0E1117", "foreground": "#E8EAED",
                "primary": "#74ACFA", "primaryForeground": "#081426", "codeForeground": "#9AC2FC",
                "sidebar": "#12161E", "card": "#171C26", "homeGlow": "#4285F438",
                "border": "#8AB4F824", "cardBorder": "#9AA0A62C",
                "link": "#8AB4F8", "success": "#5ED480", "warning": "#FCD056", "error": "#F48078",
                "sidebarStrong": "#0A0D12", "cardStrong": "#1E2432",
                "borderStrong": "#8AB4F84D", "cardBorderStrong": "#A4C4FA59",
            },
            "syntax": {
                "comment": "#8490A0", "punctuation": "#9AA5B4", "property": "#8AB4F8",
                "deleted": "#F48078", "inserted": "#5ED480", "tag": "#78AEFA",
                "constant": "#FCD056", "number": "#FCD056", "string": "#6AD98A",
                "attrName": "#9EC4FC", "builtin": "#7EB0FA", "operator": "#A2ADBC",
                "variable": "#E6E8EC", "attrValue": "#6AD98A", "keyword": "#F4857D",
                "function": "#82B4FC", "className": "#F7CE68", "regex": "#F2996E",
            },
            # Painterly Google/Alphabet primary quad: Cobalt Blue, Vermilion Red, Ochre Gold, Viridian Green
            "washes": [
                ((0.24, 0.52, 0.96), (0.36, 0.64, 0.99), (0.14, 0.34, 0.76), 0.68, 0.30),
                ((0.90, 0.32, 0.28), (0.95, 0.46, 0.40), (0.64, 0.16, 0.14), 0.54, 0.24),
                ((0.96, 0.74, 0.16), (0.98, 0.82, 0.34), (0.70, 0.48, 0.08), 0.44, 0.22),
                ((0.22, 0.68, 0.38), (0.34, 0.80, 0.50), (0.12, 0.46, 0.24), 0.54, 0.24),
            ],
            "col_colors": ("#74ACFA", "#5ED480", "#FCD056"),
            "seed_base": 1210,
        },
        "light": {
            "id": "lavis-alphabet-jour",
            "asset_prefix": "alphabet-jour",
            "bg_grad": ("#FBFBF8", "#F9F9F6", "#F3F4F1"),
            "seeds": {
                "background": "#F9F9F6", "foreground": "#202124",
                "primary": "#1A64D0", "primaryForeground": "#FFFFFF", "codeForeground": "#1756B5",
                "sidebar": "#F1F3F4", "card": "#FFFFFF", "homeGlow": "#4285F430",
                "border": "#3C404322", "cardBorder": "#5F636828",
                "link": "#1A64D0", "success": "#1B7A3B", "warning": "#965E00", "error": "#C5221F",
                "sidebarStrong": "#E8EAED", "cardStrong": "#FFFFFF",
                "borderStrong": "#3C40434A", "cardBorderStrong": "#5F636854",
            },
            "syntax": {
                "comment": "#666C75", "punctuation": "#545A63", "property": "#195EC4",
                "deleted": "#C5221F", "inserted": "#1B7A3B", "tag": "#1A64D0",
                "constant": "#945B00", "number": "#945B00", "string": "#1B783B",
                "attrName": "#185ABC", "builtin": "#1A64D0", "operator": "#545A63",
                "variable": "#202124", "attrValue": "#1B783B", "keyword": "#C22723",
                "function": "#1960C8", "className": "#8C5800", "regex": "#B83520",
            },
            # Clean archival rag paper with Cobalt Blue, Vermilion Red, Sunlit Ochre Yellow & Viridian Green
            "washes": [
                ((0.54, 0.74, 0.98), (0.32, 0.56, 0.95), (0.14, 0.34, 0.78), 0.74, 0.44),
                ((0.96, 0.62, 0.56), (0.90, 0.38, 0.34), (0.72, 0.18, 0.16), 0.64, 0.36),
                ((0.99, 0.88, 0.46), (0.96, 0.76, 0.22), (0.82, 0.54, 0.08), 0.66, 0.38),
                ((0.56, 0.86, 0.64), (0.30, 0.72, 0.44), (0.14, 0.50, 0.26), 0.66, 0.38),
            ],
            "col_colors": ("#4285F4", "#34A853", "#FBBC05"),
            "seed_base": 1250,
        },
    },
]


def verify_all_contrasts():
    """Verify WCAG AA compliance across every theme seed and syntax token."""
    failures = []
    for col in COLLECTIONS:
        for mode_key in ("dark", "light"):
            cfg = col[mode_key]
            s = cfg["seeds"]
            bg, card, sidebar = s["background"], s["card"], s["sidebar"]
            checks = [
                ("fg/bg", s["foreground"], bg, 4.5),
                ("fg/card", s["foreground"], card, 4.5),
                ("fg/sidebar", s["foreground"], sidebar, 4.5),
                ("primaryFg/primary", s["primaryForeground"], s["primary"], 4.5),
                ("primary/bg", s["primary"], bg, 3.0),
                ("codeFg/bg", s["codeForeground"], bg, 4.5),
                ("codeFg/card", s["codeForeground"], card, 4.5),
                ("link/bg", s["link"], bg, 4.5),
                ("link/card", s["link"], card, 4.5),
                ("success/bg", s["success"], bg, 3.0),
                ("success/card", s["success"], card, 3.0),
                ("warning/bg", s["warning"], bg, 3.0),
                ("warning/card", s["warning"], card, 3.0),
                ("error/bg", s["error"], bg, 3.0),
                ("error/card", s["error"], card, 3.0),
            ]
            for tok, val in cfg["syntax"].items():
                req = 3.0 if tok == "comment" else 4.5
                checks.append((f"syn.{tok}/bg", val, bg, req))
                checks.append((f"syn.{tok}/card", val, card, req))
            min_r = 99.0
            for cname, a, b, req in checks:
                r = contrast_ratio(a, b)
                min_r = min(min_r, r)
                if r < req:
                    failures.append((cfg["id"], cname, a, b, r, req))
            print(f"  WCAG {cfg['id']:24s}: OK (min={min_r:.2f}:1)")
    if failures:
        for f in failures:
            print("  FAIL:", f)
        raise SystemExit(1)


# ---------------------------------------------------------------------------
# Procedural Organic Watercolor Shader Engine (strictly Y-periodic, 1 core)
# ---------------------------------------------------------------------------
def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def quintic(t):
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def sample_periodic(grid, u, v):
    gh, gw = grid.shape
    u_mod = np.mod(u, gw)
    v_mod = np.mod(v, gh)
    x0 = np.floor(u_mod).astype(np.int32)
    y0 = np.floor(v_mod).astype(np.int32)
    fx = quintic(np.clip(u_mod - x0, 0.0, 1.0))
    fy = quintic(np.clip(v_mod - y0, 0.0, 1.0))
    x0 = x0 % gw
    y0 = y0 % gh
    x1 = (x0 + 1) % gw
    y1 = (y0 + 1) % gh
    c00 = grid[y0, x0]
    c10 = grid[y0, x1]
    c01 = grid[y1, x0]
    c11 = grid[y1, x1]
    return (c00 + (c10 - c00) * fx) * (1.0 - fy) + (c01 + (c11 - c01) * fx) * fy


def fbm_periodic_y(x, y, seed, octaves):
    rng = np.random.default_rng(seed)
    out = np.zeros_like(x, dtype=np.float32)
    amp_sum = 0.0
    for gx, gy, amp, scale_x in octaves:
        grid = rng.normal(0.0, 0.72, (gy, gx)).astype(np.float32)
        ox = float(rng.uniform(0.0, gx))
        oy = float(rng.uniform(0.0, gy))
        out += amp * sample_periodic(grid, x * scale_x + ox, y * gy + oy)
        amp_sum += amp
    return out / max(amp_sum, 1e-6)


_PAPER_CACHE = {}


def get_paper_tile(dark=False):
    key = "dark" if dark else "light"
    if key in _PAPER_CACHE:
        return _PAPER_CACHE[key]
    size = 256
    rng = np.random.default_rng(88 if dark else 77)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / float(size)
    v = yy / float(size)

    def tile_noise(nx, ny):
        g = rng.uniform(-1.0, 1.0, (ny, nx)).astype(np.float32)
        return sample_periodic(g, u * nx, v * ny)

    h = (
        0.34 * tile_noise(12, 12)
        + 0.30 * tile_noise(26, 26)
        + 0.20 * tile_noise(56, 56)
        + 0.09 * tile_noise(18, 72)
        + 0.07 * tile_noise(72, 18)
    ).astype(np.float32)
    h = (h - h.min()) / max(float(h.max() - h.min()), 1e-5)
    dx = np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)
    dy = np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)
    shade = dx * 0.72 + dy * 0.69

    if not dark:
        val = np.clip(0.988 + 0.12 * shade - 0.020 * (1.0 - h), 0.88, 1.0)
        rgb = np.stack([val, val * 0.996, val * 0.990], axis=-1)
    else:
        val = np.clip(0.50 + 0.38 * shade + 0.08 * (h - 0.5), 0.25, 0.75)
        rgb = np.stack([val * 0.94, val * 0.98, np.clip(val * 1.05, 0.0, 1.0)], axis=-1)

    img = Image.fromarray(np.clip(rgb * 255.0 + 0.5, 0, 255).astype(np.uint8), mode="RGB")
    buf = io.BytesIO()
    img.save(buf, format="WEBP", quality=92, method=6)
    res = (base64.b64encode(buf.getvalue()).decode("ascii"), rgb)
    _PAPER_CACHE[key] = res
    return res


def fbm_periodic_xy(xn, yn, seed, octaves):
    """Strictly 1-periodic 2D fBm in BOTH x and y -> seamless rise, diagonal, and 4D parallax!"""
    rng = np.random.default_rng(seed)
    out = np.zeros_like(xn, dtype=np.float32)
    amp_sum = 0.0
    for gx, gy, amp in octaves:
        grid = rng.uniform(-1.0, 1.0, (gy, gx)).astype(np.float32)
        ox = float(rng.uniform(0.0, gx))
        oy = float(rng.uniform(0.0, gy))
        out += amp * sample_periodic(grid, xn * gx + ox, yn * gy + oy)
        amp_sum += amp
    return out / max(amp_sum, 1e-6)


def render_tileable_xy_wash(
    w, h, seed, lobes, color_inner, color_mid, color_edge,
    max_alpha=0.90, threshold=0.38, softness=0.145, edge_boost=0.50,
    hollow=0.30, gran_amp=0.18,
):
    """Render an RGBA watercolor layer that tiles seamlessly in BOTH X and Y (zero seams in any direction)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    xn = xx / float(w)
    yn = yy / float(h)
    aspect = w / float(h)

    qx = fbm_periodic_xy(xn, yn, seed + 1, [(4, 3, 1.0), (8, 6, 0.50), (16, 12, 0.22)])
    qy = fbm_periodic_xy(xn, yn, seed + 2, [(4, 3, 1.0), (8, 6, 0.50), (16, 12, 0.22)])
    xw1 = xn + 0.16 * qx
    yw1 = yn + 0.16 * qy

    rx = fbm_periodic_xy(xw1, yw1, seed + 3, [(6, 4, 1.0), (12, 8, 0.45)])
    ry = fbm_periodic_xy(xw1, yw1, seed + 4, [(6, 4, 1.0), (12, 8, 0.45)])
    xw = xn + 0.16 * qx + 0.09 * rx
    yw = yn + 0.16 * qy + 0.10 * ry

    env = np.zeros((h, w), dtype=np.float32)
    for cx_n, cy_n, rx_n, ry_n, ang, weight in lobes:
        ca, sa = math.cos(ang), math.sin(ang)
        for shift_x in (-1.0, 0.0, 1.0):
            dx = (xw - (cx_n + shift_x)) * aspect
            for shift_y in (-1.0, 0.0, 1.0):
                dy = yw - (cy_n + shift_y)
                u = (dx * ca + dy * sa) / (rx_n * aspect)
                v = (-dx * sa + dy * ca) / ry_n
                env += weight * np.exp(-1.55 * (u * u + v * v)).astype(np.float32)

    f_main = fbm_periodic_xy(xw, yw, seed + 10, [(5, 4, 1.0), (10, 8, 0.54), (20, 16, 0.26)])
    f_fine = fbm_periodic_xy(xw, yw, seed + 11, [(18, 14, 1.0), (36, 28, 0.48)])
    gran_field = fbm_periodic_xy(xn, yn, seed + 20, [(12, 10, 0.50), (26, 22, 0.30), (62, 52, 0.20)])
    granulation = np.clip(1.0 + gran_amp * gran_field, 0.72, 1.28)

    wet = env + 0.34 * f_main + 0.12 * f_fine
    outer = smoothstep(threshold - softness, threshold + softness * 0.92, wet)
    interior = smoothstep(threshold + 0.13, threshold + 0.50, wet)
    body = outer * (1.0 - hollow * 0.52 * interior)

    ring_c = threshold + 0.052
    ring_w = max(softness * 0.56, 0.038)
    ring = np.exp(-0.5 * ((wet - ring_c) / ring_w) ** 2).astype(np.float32)
    ring_var = smoothstep(-0.32, 0.42, f_fine + 0.35 * gran_field)
    edge = ring * (0.45 + 0.85 * ring_var) * edge_boost

    alpha = np.clip((body * granulation + edge * (0.72 + 0.55 * granulation)) * max_alpha, 0.0, 1.0)
    alpha = np.where(alpha < 0.004, 0.0, alpha)

    c_in = np.array(color_inner, dtype=np.float32)[None, None, :]
    c_md = np.array(color_mid, dtype=np.float32)[None, None, :]
    c_ed = np.array(color_edge, dtype=np.float32)[None, None, :]

    t_mid = smoothstep(-0.45, 0.45, f_main + 0.25 * gran_field)[..., None]
    rgb = c_in * (1.0 - t_mid) + c_md * t_mid
    t_edge = np.clip(edge / max(edge_boost, 0.1) * 0.85, 0.0, 0.92)[..., None]
    rgb = rgb * (1.0 - t_edge) + c_ed * t_edge

    vis = (alpha > 0)[..., None]
    rgb = np.where(vis, rgb, c_in)

    rgba = np.empty((h, w, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(rgb * 255.0 + 0.5, 0, 255).astype(np.uint8)
    rgba[..., 3] = np.clip(alpha * 255.0 + 0.5, 0, 255).astype(np.uint8)
    return Image.fromarray(rgba, mode="RGBA")


def build_unified_svg(cfg, out_path, speed=2.0, is_dark=False):
    """Build one unified XY-tileable, stationary-paper, responsive, chroma-breathing SVG (<= 485 KiB) shared by Home & Chat."""
    t0 = time.time()
    vw, vh = 1920, 1080
    tile_w, tile_h = 1920, 1024
    paper_b64, _ = get_paper_tile(dark=is_dark)

    bg_top, bg_mid, bg_bot = cfg["bg_grad"]
    blend_mode = "screen" if is_dark else "multiply"
    paper_blend = "soft-light" if is_dark else "multiply"
    paper_op = "0.22" if is_dark else "0.64"

    sw, sh = 960, 560
    seed_base = cfg["seed_base"]

    # Full-1920px XY-tileable sculpted lobes (zero visible horizontal repetition!) framing left/right flanks cleanly
    layout = [
        [(0.16, 0.24, 0.24, 0.26, -0.26, 1.04), (0.84, 0.72, 0.24, 0.25,  0.22, 0.98)],
        [(0.82, 0.26, 0.25, 0.26,  0.24, 1.04), (0.18, 0.76, 0.24, 0.25, -0.20, 0.96)],
        [(0.32, 0.48, 0.22, 0.23,  0.26, 0.98), (0.94, 0.92, 0.22, 0.22, -0.24, 0.92)],
        [(0.68, 0.14, 0.22, 0.23, -0.22, 0.96), (0.06, 0.62, 0.22, 0.22,  0.24, 0.92)],
    ]

    sprite_imgs = []
    for idx, (wash, lobes) in enumerate(zip(cfg["washes"], layout)):
        c_in, c_md, c_ed, op_home, _op_chat = wash
        im = render_tileable_xy_wash(
            sw, sh, seed_base + idx * 11, lobes, c_in, c_md, c_ed,
            max_alpha=0.90, threshold=0.39, softness=0.140,
            edge_boost=0.44 if is_dark else 0.52,
            hollow=0.30, gran_amp=0.14 if is_dark else 0.20,
        )
        sprite_imgs.append((idx + 1, im, op_home))

    sp = max(speed, 0.25) / 2.0
    d_r = [16.5 / sp, 19.5 / sp, 14.0 / sp, 22.0 / sp]
    d_s = [11.5 / sp, 14.5 / sp, 18.5 / sp, 21.5 / sp]

    def encode_rgba(im, q, aq):
        buf = io.BytesIO()
        im.save(buf, format="WEBP", quality=q, alpha_quality=aq, method=6)
        raw = buf.getvalue()
        return base64.b64encode(raw).decode("ascii"), len(raw)

    def assemble(q, aq, sf):
        def_pats = []
        groups = []
        # Distinct x-offsets per layer so patterns never stack identically
        x_offs = [0, 340, 680, 980]
        for (lid, im, op), xo in zip(sprite_imgs, x_offs):
            use_im = im if sf >= 0.999 else im.resize((int(im.width * sf), int(im.height * sf)), Image.Resampling.LANCZOS)
            b64, _ = encode_rgba(use_im, q, aq)
            def_pats.append(
                f'    <pattern id="pat-{lid}" x="{xo}" y="0" width="{tile_w}" height="{tile_h}" patternUnits="userSpaceOnUse">\n'
                f'      <image href="data:image/webp;base64,{b64}" width="{tile_w}" height="{tile_h}" preserveAspectRatio="none"/>\n'
                f'    </pattern>'
            )
            # 3x3 tiled rect (-tile_w .. +2*tile_w, -tile_h .. +2*tile_h) supports seamless rise, fall, diagonal & 4D parallax!
            groups.append(
                f'        <g class="s{lid}" opacity="{op:.2f}">\n'
                f'          <g class="r{lid}">\n'
                f'            <rect x="-{tile_w}" y="-{tile_h}" width="{tile_w * 3 + vw}" height="{tile_h * 3 + vh}" fill="url(#pat-{lid})"/>\n'
                f'          </g>\n'
                f'        </g>'
            )

        return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vw} {vh}" preserveAspectRatio="xMidYMid slice">
  <style>
    /* lavis: speed={speed:.2f} motion=rise chroma=on */
    @keyframes riseWash {{ from {{ transform: translate3d(0px, 0px, 0px); }} to {{ transform: translate3d(0px, -{tile_h}px, 0px); }} }}
    @keyframes sway1 {{ 0%, 100% {{ transform: translateX(0px); }} 50% {{ transform: translateX(34px); }} }}
    @keyframes sway2 {{ 0%, 100% {{ transform: translateX(0px); }} 50% {{ transform: translateX(-38px); }} }}
    @keyframes sway3 {{ 0%, 100% {{ transform: translateX(0px); }} 50% {{ transform: translateX(28px); }} }}
    @keyframes sway4 {{ 0%, 100% {{ transform: translateX(0px); }} 50% {{ transform: translateX(-32px); }} }}
    @keyframes chromaDrift {{
      0%, 100% {{ filter: hue-rotate(0deg) saturate(1.00); }}
      33% {{ filter: hue-rotate(5deg) saturate(1.04); }}
      66% {{ filter: hue-rotate(-5deg) saturate(0.97); }}
    }}
    .chroma-wrap {{ animation: chromaDrift 56.0s ease-in-out infinite; }}
    .r1 {{ animation: riseWash {d_r[0]:.2f}s linear -2.0s infinite; }}
    .r2 {{ animation: riseWash {d_r[1]:.2f}s linear -7.5s infinite; }}
    .r3 {{ animation: riseWash {d_r[2]:.2f}s linear -4.2s infinite; }}
    .r4 {{ animation: riseWash {d_r[3]:.2f}s linear -11.0s infinite; }}
    .s1 {{ animation: sway1 {d_s[0]:.2f}s ease-in-out -2s infinite; }}
    .s2 {{ animation: sway2 {d_s[1]:.2f}s ease-in-out -5s infinite; }}
    .s3 {{ animation: sway3 {d_s[2]:.2f}s ease-in-out -8s infinite; }}
    .s4 {{ animation: sway4 {d_s[3]:.2f}s ease-in-out -11s infinite; }}
    @media (max-width: 960px), (orientation: portrait) {{
      .wash-stage {{ opacity: 0.72; }}
      .s1, .s2, .s3, .s4 {{ animation-play-state: paused; }}
    }}
    @media (prefers-contrast: more) {{
      .wash-stage {{ opacity: 0.42 !important; }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .r1, .r2, .r3, .r4, .s1, .s2, .s3, .s4, .chroma-wrap {{ animation: none !important; }}
    }}
  </style>
  <defs>
    <linearGradient id="paper-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{bg_top}"/>
      <stop offset="50%" stop-color="{bg_mid}"/>
      <stop offset="100%" stop-color="{bg_bot}"/>
    </linearGradient>
    <pattern id="paper-tooth" width="256" height="256" patternUnits="userSpaceOnUse">
      <image href="data:image/webp;base64,{paper_b64}" width="256" height="256"/>
    </pattern>
{chr(10).join(def_pats)}
    <linearGradient id="center-fade-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="16%" stop-color="#f2f2f2"/>
      <stop offset="30%" stop-color="#7a7a7a"/>
      <stop offset="42%" stop-color="#2b2b2b"/>
      <stop offset="50%" stop-color="#1f1f1f"/>
      <stop offset="58%" stop-color="#2b2b2b"/>
      <stop offset="70%" stop-color="#7a7a7a"/>
      <stop offset="84%" stop-color="#f2f2f2"/>
      <stop offset="100%" stop-color="#ffffff"/>
    </linearGradient>
    <mask id="center-fade-mask" maskUnits="userSpaceOnUse" x="0" y="0" width="{vw}" height="{vh}">
      <rect width="{vw}" height="{vh}" fill="url(#center-fade-grad)"/>
    </mask>
  </defs>
  <rect width="{vw}" height="{vh}" fill="url(#paper-bg)"/>
  <!-- Stationary cold-press Arches cotton paper tooth -->
  <rect width="{vw}" height="{vh}" fill="url(#paper-tooth)" opacity="{paper_op}" style="mix-blend-mode:{paper_blend}"/>
  <g class="wash-stage" style="mix-blend-mode:{blend_mode}">
    <g class="chroma-wrap">
      <g class="wash-group" mask="url(#center-fade-mask)">
{chr(10).join(groups)}
      </g>
    </g>
  </g>
  <rect width="{vw}" height="{vh}" fill="url(#paper-tooth)" opacity="{float(paper_op) * 0.42:.2f}" style="mix-blend-mode:{paper_blend}"/>
</svg>
'''

    # Target <= 480 KiB so tune_lavis.py always has >= 32 KiB headroom under the 512 KiB limit
    for q, aq, sf in [
        (95, 97, 1.00),
        (92, 95, 1.00),
        (90, 93, 1.00),
        (92, 95, 0.90),
        (90, 93, 0.85),
        (89, 92, 0.78),
        (88, 91, 0.70),
        (86, 89, 0.62),
    ]:
        svg = assemble(q, aq, sf)
        raw_len = len(svg.encode("utf-8"))
        if raw_len <= 480 * 1024:
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(svg)
            print(f"  [svg] {os.path.basename(out_path):30s} q={q}/aq={aq} sf={sf} ({raw_len/1024:5.1f} KiB) in {time.time()-t0:.2f}s")
            return
    raise RuntimeError(f"{out_path} exceeded 512 KiB")


def write_theme_json(col, mode_key):
    cfg = col[mode_key]
    p = cfg["asset_prefix"]
    shared_src = f"assets/lavis-{p}.svg"
    # Shared SVG between Home and Chat -> progressive center-transparency mask keeps flanks vivid & center crystal-clear!
    chat_op = 0.86 if mode_key == "dark" else 0.90
    data = {
        "id": cfg["id"],
        "label": col["label"],
        "mode": mode_key,
        "seeds": cfg["seeds"],
        "syntax": cfg["syntax"],
        "wallpapers": {
            "home": {"src": shared_src, "rendering": "auto", "opacity": 1},
            "chat": {"src": shared_src, "rendering": "auto", "opacity": chat_op},
        },
    }
    out = os.path.join(THEMES_DIR, f"{cfg['id']}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--speed", type=float, default=2.0, help="Animation speed multiplier (default: 2.0)")
    p.add_argument("--force", action="store_true", help="Regenerate existing SVGs")
    p.add_argument("--check-only", action="store_true", help="Only verify WCAG contrasts")
    p.add_argument("--collections", nargs="*", help="Filter specific collection slugs")
    args = p.parse_args()

    print(f"1. Verifying WCAG AA contrast across all {len(COLLECTIONS) * 2} themes...")
    verify_all_contrasts()
    if args.check_only:
        return

    os.makedirs(THEMES_DIR, exist_ok=True)
    os.makedirs(ASSETS_DIR, exist_ok=True)

    target_cols = COLLECTIONS if not args.collections else [c for c in COLLECTIONS if c["slug"] in args.collections]

    print("2. Writing theme JSONs & building unified XY-tileable responsive watercolor SVGs (1 CPU core)...")
    for col in target_cols:
        for mode_key in ("dark", "light"):
            is_dark = mode_key == "dark"
            cfg = col[mode_key]
            prefix = cfg["asset_prefix"]
            write_theme_json(col, mode_key)

            out_svg = os.path.join(ASSETS_DIR, f"lavis-{prefix}.svg")
            if args.force or not os.path.exists(out_svg):
                build_unified_svg(cfg, out_svg, speed=args.speed, is_dark=is_dark)
            else:
                print(f"  [svg] {os.path.basename(out_svg):30s} (kept existing)")



if __name__ == "__main__":
    main()
