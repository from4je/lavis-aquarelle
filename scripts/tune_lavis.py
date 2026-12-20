#!/usr/bin/env python3
"""
Lavis Aquarelle v2.6.0 — Zero-Dependency Instant Theme Tuner (Python stdlib only)

Instantly tunes speed, flow direction (rise, fall, diagonal, parallax-4d, breathe, still),
ambient chromatic breathing (chroma), wash intensity, paper grain (smooth/fine/rough),
hue/saturation shifts, and Home/Chat opacity across Lavis Aquarelle themes in < 0.1s.

All edits are cumulative and support named profiles + portable JSON presets.

Usage examples:
  python3 scripts/tune_lavis.py --status
  python3 scripts/tune_lavis.py --profile zen
  python3 scripts/tune_lavis.py --theme aquarelle --motion parallax-4d --speed 1.5
  python3 scripts/tune_lavis.py --chat-opacity 0.45 --chroma off
  python3 scripts/tune_lavis.py --save-preset ~/.config/lavis-preset.json
  python3 scripts/tune_lavis.py --load-preset ~/.config/lavis-preset.json
  python3 scripts/tune_lavis.py --reset
"""

import argparse
import glob
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

PLUGIN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(PLUGIN_DIR, "assets")
THEMES_DIR = os.path.join(PLUGIN_DIR, "themes")

SLUG_TO_PREFIX = {
    "aquarelle": ("nuit", "jour"),
    "sumie": ("sumie-nuit", "sumie-jour"),
    "botanique": ("botanique-nuit", "botanique-jour"),
    "cyanotype": ("cyanotype-nuit", "cyanotype-jour"),
    "crepuscule": ("crepuscule-nuit", "crepuscule-jour"),
    "sakura": ("sakura-nuit", "sakura-jour"),
    "boreal": ("boreal-nuit", "boreal-jour"),
    "carnet": ("carnet-nuit", "carnet-jour"),
    "alphabet": ("alphabet-nuit", "alphabet-jour"),
}

PREFIX_TO_THEME_ID = {
    "nuit": "lavis-aquarelle-nuit",
    "jour": "lavis-aquarelle-jour",
}

PAPER_MULT = {"smooth": 0.25, "fine": 1.00, "rough": 1.45}
PAPER_OP_V26 = {"smooth": 0.00, "fine": 0.69, "rough": 1.00}
INTENSITY_PRESETS = {
    "subtle": (0.60, 0.95),
    "balanced": (1.00, 1.00),
    "vivid": (1.00, 1.22),
}
PROFILES = {
    "default": {"speed": 0.67, "motion": "rise",        "chroma": "off", "intensity": "balanced", "paper": "fine",   "center_fade": 0.88, "home_opacity": 1.00, "chat_opacity": None},
    "zen":     {"speed": 0.45, "motion": "breathe",     "chroma": "off", "intensity": "subtle",   "paper": "fine",   "center_fade": 0.92, "home_opacity": 0.95, "chat_opacity": 0.78},
    "focus":   {"speed": 0.50, "motion": "rise",        "chroma": "off", "intensity": "subtle",   "paper": "smooth", "center_fade": 0.96, "home_opacity": 0.90, "chat_opacity": 0.72},
    "dynamic": {"speed": 1.60, "motion": "parallax-4d", "chroma": "on",  "intensity": "vivid",    "paper": "fine",   "center_fade": 0.82, "home_opacity": 1.00, "chat_opacity": 0.92},
    "gallery": {"speed": 1.00, "motion": "still",       "chroma": "off", "intensity": "balanced", "paper": "rough",  "center_fade": 0.75, "home_opacity": 1.00, "chat_opacity": 0.86},
}


def theme_json_for_prefix(prefix):
    tid = PREFIX_TO_THEME_ID.get(prefix, f"lavis-{prefix}")
    fp = os.path.join(THEMES_DIR, f"{tid}.json")
    return fp if os.path.exists(fp) else None


def resolve_targets(themes, mode):
    if not themes or "all" in themes:
        stems = set()
        for path in glob.glob(os.path.join(ASSETS_DIR, "lavis-*.svg")):
            stems.add(os.path.basename(path)[len("lavis-"):-len(".svg")])
        prefixes = sorted(stems)
    else:
        prefixes = []
        for t in themes:
            t_low = t.lower().strip()
            if t_low in SLUG_TO_PREFIX:
                dark_p, light_p = SLUG_TO_PREFIX[t_low]
                if mode in ("dark", "both"):
                    prefixes.append(dark_p)
                if mode in ("light", "both"):
                    prefixes.append(light_p)
            else:
                if mode in ("dark", "both"):
                    prefixes.append(f"{t_low}-nuit")
                if mode in ("light", "both"):
                    prefixes.append(f"{t_low}-jour")

    out = []
    for p in prefixes:
        is_dark = p.endswith("nuit") or p.endswith("dark")
        if mode == "dark" and not is_dark:
            continue
        if mode == "light" and is_dark:
            continue
        fp = os.path.join(ASSETS_DIR, f"lavis-{p}.svg")
        if os.path.exists(fp):
            out.append((p, fp, is_dark))
    return out


def parse_current_state(txt, is_dark, prefix):
    state = {
        "speed": 0.67,
        "motion": "rise",
        "chroma": "off",
        "opacity": 1.0,
        "hue": 0.0,
        "saturate": 1.0,
        "paper": "fine",
        "center_fade": 0.88,
        "home_opacity": 1.0,
        "chat_opacity": 0.86 if is_dark else 0.90,
    }

    meta_m = re.search(r"/\*\s*lavis:\s*speed=([0-9.]+)\s+motion=([\w-]+)(?:\s+chroma=(\w+))?\s*\*/", txt)
    if meta_m:
        state["speed"] = float(meta_m.group(1))
        state["motion"] = meta_m.group(2)
        if meta_m.group(3):
            state["chroma"] = meta_m.group(3)

    g_m = re.search(
        r'<g class="wash-stage"(?: style="([^"]*)")?(?: opacity="([0-9.]+)")?>',
        txt,
    ) or re.search(
        r'<g style="(mix-blend-mode:(?:screen|multiply)[^"]*)"(?: opacity="([0-9.]+)")?>',
        txt,
    )
    if g_m:
        style_s = g_m.group(1) or ""
        op_s = g_m.group(2)
        if op_s is not None:
            state["opacity"] = float(op_s)
        hm = re.search(r"hue-rotate\(([+-]?[0-9.]+)deg\)", style_s)
        if hm:
            state["hue"] = float(hm.group(1))
        sm = re.search(r"saturate\(([0-9.]+)\)", style_s)
        if sm:
            state["saturate"] = float(sm.group(1))

    pm_v26 = re.search(
        r'<rect class="paper-grain" width="\d+" height="\d+" fill="url\(#paper-tooth\)" opacity="([0-9.]+)"/>',
        txt,
    )
    if pm_v26:
        op_val = float(pm_v26.group(1))
        state["paper"] = min(PAPER_OP_V26, key=lambda k: abs(PAPER_OP_V26[k] - op_val))
    else:
        paper_blend = "soft-light" if is_dark else "multiply"
        pm = re.search(
            r'<rect width="\d+" height="\d+" fill="url\(#paper-tooth\)" opacity="([0-9.]+)" style="mix-blend-mode:'
            + paper_blend + r'"/>',
            txt,
        )
        if pm:
            base_default = 0.22 if is_dark else 0.64
            ratio = float(pm.group(1)) / max(base_default, 1e-4)
            state["paper"] = min(PAPER_MULT, key=lambda k: abs(PAPER_MULT[k] - ratio))

    cv_m = re.search(r'id="center-veil-grad".*?<stop offset="50%" stop-color="[^"]+" stop-opacity="([0-9.]+)"/>', txt, re.S)
    if cv_m:
        state["center_fade"] = round(float(cv_m.group(1)), 2)
    else:
        cf_m = re.search(r'id="center-fade-grad".*?<stop offset="50%" stop-color="#([0-9a-fA-F]{2})', txt, re.S)
        if cf_m:
            center_luma = int(cf_m.group(1), 16) / 255.0
            state["center_fade"] = round(1.0 - center_luma, 2)

    tj = theme_json_for_prefix(prefix)
    if tj:
        try:
            with open(tj, encoding="utf-8") as f:
                d = json.load(f)
            wp = d.get("wallpapers", {})
            if "home" in wp and "opacity" in wp["home"]:
                state["home_opacity"] = float(wp["home"]["opacity"])
            if "chat" in wp and "opacity" in wp["chat"]:
                state["chat_opacity"] = float(wp["chat"]["opacity"])
        except Exception:
            pass
    return state


def build_style_block(speed, motion, chroma, tile_w=1920, tile_h=1024):
    sp = max(speed, 0.15) / 2.0
    d_r = [16.5 / sp, 19.5 / sp, 14.0 / sp, 22.0 / sp]
    d_s = [11.5 / sp, 14.5 / sp, 18.5 / sp, 21.5 / sp]
    meta = f"/* lavis: speed={speed:.2f} motion={motion} chroma={chroma} */"

    chroma_css = (
        """    @keyframes chromaDrift {
      0%, 100% { filter: hue-rotate(0deg) saturate(1.00); }
      33% { filter: hue-rotate(5deg) saturate(1.04); }
      66% { filter: hue-rotate(-5deg) saturate(0.97); }
    }
    .chroma-wrap { animation: chromaDrift 56.0s ease-in-out infinite; }"""
        if chroma == "on" and motion != "still"
        else "    .chroma-wrap { animation: none; }"
    )

    responsive_css = """    @media (max-width: 960px), (orientation: portrait) {
      .wash-stage { opacity: 0.72; }
      .s1, .s2, .s3, .s4 { animation-play-state: paused; }
    }
    @media (prefers-contrast: more) {
      .wash-stage { opacity: 0.42 !important; }
    }
    @media (prefers-reduced-motion: reduce) {
      .r1, .r2, .r3, .r4, .s1, .s2, .s3, .s4, .chroma-wrap { animation: none !important; }
    }"""

    if motion == "still":
        return f"""  <style>
    {meta}
    .r1, .r2, .r3, .r4, .s1, .s2, .s3, .s4, .chroma-wrap {{ animation: none; }}
    .r1 {{ transform: translate3d(0px, -180px, 0px); }}
    .r2 {{ transform: translate3d(0px, -420px, 0px); }}
    .r3 {{ transform: translate3d(0px, -310px, 0px); }}
    .r4 {{ transform: translate3d(0px, -560px, 0px); }}
{responsive_css}
  </style>"""

    if motion == "parallax-4d":
        d4 = [26.0 / sp, 22.0 / sp, 19.0 / sp, 29.0 / sp]
        return f"""  <style>
    {meta}
    @keyframes p4a {{ from {{ transform: translate3d(0px, 0px, 0px); }} to {{ transform: translate3d({tile_w}px, -{tile_h}px, 0px); }} }}
    @keyframes p4b {{ from {{ transform: translate3d(0px, 0px, 0px); }} to {{ transform: translate3d(-{tile_w}px, -{tile_h}px, 0px); }} }}
    @keyframes p4c {{ from {{ transform: translate3d(0px, 0px, 0px); }} to {{ transform: translate3d({tile_w}px, {tile_h}px, 0px); }} }}
    @keyframes p4d {{ from {{ transform: translate3d(0px, 0px, 0px); }} to {{ transform: translate3d(-{tile_w}px, {tile_h}px, 0px); }} }}
{chroma_css}
    .r1 {{ animation: p4a {d4[0]:.2f}s linear -3.0s infinite; }}
    .r2 {{ animation: p4b {d4[1]:.2f}s linear -8.0s infinite; }}
    .r3 {{ animation: p4c {d4[2]:.2f}s linear -5.0s infinite; }}
    .r4 {{ animation: p4d {d4[3]:.2f}s linear -12.0s infinite; }}
    .s1, .s2, .s3, .s4 {{ animation: none; }}
{responsive_css}
  </style>"""

    if motion == "diagonal":
        dd = [24.0 / sp, 28.0 / sp, 20.0 / sp, 32.0 / sp]
        return f"""  <style>
    {meta}
    @keyframes diagWash {{ from {{ transform: translate3d(0px, 0px, 0px); }} to {{ transform: translate3d({tile_w}px, -{tile_h}px, 0px); }} }}
{chroma_css}
    .r1 {{ animation: diagWash {dd[0]:.2f}s linear -2.0s infinite; }}
    .r2 {{ animation: diagWash {dd[1]:.2f}s linear -8.0s infinite; }}
    .r3 {{ animation: diagWash {dd[2]:.2f}s linear -4.5s infinite; }}
    .r4 {{ animation: diagWash {dd[3]:.2f}s linear -12.0s infinite; }}
    .s1, .s2, .s3, .s4 {{ animation: none; }}
{responsive_css}
  </style>"""

    if motion == "fall":
        kf_wash = f"@keyframes riseWash {{ from {{ transform: translate3d(0px, -{tile_h}px, 0px); }} to {{ transform: translate3d(0px, 0px, 0px); }} }}"
        anim_r = [f"riseWash {d:.2f}s linear {off} infinite" for d, off in zip(d_r, ["-2.0s", "-7.5s", "-4.2s", "-11.0s"])]
    elif motion == "breathe":
        kf_wash = (
            "@keyframes riseWash { "
            "0%, 100% { transform: translate3d(0px, -240px, 0px); } "
            "50% { transform: translate3d(0px, -304px, 0px); } }"
        )
        anim_r = [f"riseWash {d * 1.15:.2f}s ease-in-out {off} infinite" for d, off in zip(d_r, ["-2.0s", "-7.5s", "-4.2s", "-11.0s"])]
    else:  # rise (default)
        kf_wash = f"@keyframes riseWash {{ from {{ transform: translate3d(0px, 0px, 0px); }} to {{ transform: translate3d(0px, -{tile_h}px, 0px); }} }}"
        anim_r = [f"riseWash {d:.2f}s linear {off} infinite" for d, off in zip(d_r, ["-2.0s", "-7.5s", "-4.2s", "-11.0s"])]

    return f"""  <style>
    {meta}
    {kf_wash}
    @keyframes sway1 {{ 0%, 100% {{ transform: translateX(0px); }} 50% {{ transform: translateX(34px); }} }}
    @keyframes sway2 {{ 0%, 100% {{ transform: translateX(0px); }} 50% {{ transform: translateX(-38px); }} }}
    @keyframes sway3 {{ 0%, 100% {{ transform: translateX(0px); }} 50% {{ transform: translateX(28px); }} }}
    @keyframes sway4 {{ 0%, 100% {{ transform: translateX(0px); }} 50% {{ transform: translateX(-32px); }} }}
{chroma_css}
    .r1 {{ animation: {anim_r[0]}; }}
    .r2 {{ animation: {anim_r[1]}; }}
    .r3 {{ animation: {anim_r[2]}; }}
    .r4 {{ animation: {anim_r[3]}; }}
    .s1 {{ animation: sway1 {d_s[0]:.2f}s ease-in-out -2s infinite; }}
    .s2 {{ animation: sway2 {d_s[1]:.2f}s ease-in-out -5s infinite; }}
    .s3 {{ animation: sway3 {d_s[2]:.2f}s ease-in-out -8s infinite; }}
    .s4 {{ animation: sway4 {d_s[3]:.2f}s ease-in-out -11s infinite; }}
{responsive_css}
  </style>"""


def build_center_veil_grad(bg_mid, fade):
    """Build zero-saveLayer horizontal paper-colored veil gradient (fade=0 -> full washes, 0.88 -> whisper, 1 -> bare center)."""
    f = max(0.0, min(1.0, fade))
    o16 = f"{0.06 * f:.3f}"
    o30 = f"{0.59 * f:.3f}"
    o42 = f"{0.94 * f:.3f}"
    o50 = f"{1.00 * f:.3f}"
    return f'''    <linearGradient id="center-veil-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{bg_mid}" stop-opacity="0"/>
      <stop offset="16%" stop-color="{bg_mid}" stop-opacity="{o16}"/>
      <stop offset="30%" stop-color="{bg_mid}" stop-opacity="{o30}"/>
      <stop offset="42%" stop-color="{bg_mid}" stop-opacity="{o42}"/>
      <stop offset="50%" stop-color="{bg_mid}" stop-opacity="{o50}"/>
      <stop offset="58%" stop-color="{bg_mid}" stop-opacity="{o42}"/>
      <stop offset="70%" stop-color="{bg_mid}" stop-opacity="{o30}"/>
      <stop offset="84%" stop-color="{bg_mid}" stop-opacity="{o16}"/>
      <stop offset="100%" stop-color="{bg_mid}" stop-opacity="0"/>
    </linearGradient>'''


def layer_use_nodes(motion, lid, tile_w=1920, tile_h=1080):
    """Exact minimal <use> tiling per layer (2 draws in rise/fall/breathe/still, 4 in diagonal/parallax-4d, zero <pattern>)."""
    if motion == "diagonal" or (motion == "parallax-4d" and lid == 1):
        coords = [(-tile_w, 0), (0, 0), (-tile_w, tile_h), (0, tile_h)]
    elif motion == "parallax-4d" and lid == 2:
        coords = [(0, 0), (tile_w, 0), (0, tile_h), (tile_w, tile_h)]
    elif motion == "parallax-4d" and lid == 3:
        coords = [(-tile_w, -tile_h), (0, -tile_h), (-tile_w, 0), (0, 0)]
    elif motion == "parallax-4d" and lid == 4:
        coords = [(0, -tile_h), (tile_w, -tile_h), (0, 0), (tile_w, 0)]
    else:
        coords = [(0, 0), (0, tile_h)]

    parts = []
    for x, y in coords:
        xa = f' x="{x}"' if x != 0 else ""
        ya = f' y="{y}"' if y != 0 else ""
        parts.append(f'<use href="#w{lid}"{xa}{ya}/>')
    return "".join(parts)


def build_center_fade_grad(fade):
    """Build smooth horizontal alpha mask gradient (fade=0 -> full washes, fade=0.88 -> delicate center whisper, fade=1 -> clear center)."""
    f = max(0.0, min(1.0, fade))
    def hx(alpha):
        v = int(round(max(0.0, min(1.0, alpha)) * 255))
        return f"#{v:02x}{v:02x}{v:02x}"
    c16 = hx(1.0 - 0.06 * f)
    c30 = hx(1.0 - 0.59 * f)
    c42 = hx(1.0 - 0.94 * f)
    c50 = hx(1.0 - f)
    return f'''    <linearGradient id="center-fade-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="16%" stop-color="{c16}"/>
      <stop offset="30%" stop-color="{c30}"/>
      <stop offset="42%" stop-color="{c42}"/>
      <stop offset="50%" stop-color="{c50}"/>
      <stop offset="58%" stop-color="{c42}"/>
      <stop offset="70%" stop-color="{c30}"/>
      <stop offset="84%" stop-color="{c16}"/>
      <stop offset="100%" stop-color="#ffffff"/>
    </linearGradient>'''


def layer_rect_bounds(motion, lid, vw=1920, vh=1080, tile_w=1920, tile_h=1024):
    """Exact minimal SVG <rect> bounds per layer so Chromium never rasterizes oversized tiles."""
    if motion == "still":
        return 0, 0, vw, vh + 580
    if motion == "breathe":
        return -48, 0, vw + 96, vh + 320
    if motion == "diagonal":
        return -tile_w, 0, tile_w + vw, vh + tile_h
    if motion == "parallax-4d":
        if lid == 1:  # 0->+W, 0->-H
            return -tile_w, 0, tile_w + vw, vh + tile_h
        if lid == 2:  # 0->-W, 0->-H
            return 0, 0, tile_w + vw, vh + tile_h
        if lid == 3:  # 0->+W, 0->+H
            return -tile_w, -tile_h, tile_w + vw, vh + tile_h
        return 0, -tile_h, tile_w + vw, vh + tile_h
    # rise / fall (default): sway +/-38px in X, 0..-tile_h in Y -> 7.5x smaller than 7680x4152!
    return -48, 0, vw + 96, vh + tile_h


def tune_theme(prefix, path, is_dark, speed, motion, chroma, intensity, opacity_override, paper, hue, saturate, center_fade, home_op, chat_op):
    with open(path, encoding="utf-8") as f:
        txt = f.read()
    cur = parse_current_state(txt, is_dark, prefix)

    # Detect SVG engine version & tile dimensions (v2.6.0 direct <image id="w1"> vs legacy <pattern id="pat-1">)
    is_v26 = '<image id="w1"' in txt
    if is_v26:
        wm = re.search(r'<image id="w1"[^>]*height="(\d+)"', txt)
        tile_w, tile_h = 1920, (int(wm.group(1)) if wm else 1080)
    else:
        pm = re.search(r'<pattern id="pat-1"[^>]*width="(\d+)" height="(\d+)"', txt)
        tile_w, tile_h = (int(pm.group(1)), int(pm.group(2))) if pm else (1920, 1024)

    if speed is not None or motion is not None or chroma is not None:
        eff_speed = cur["speed"] if speed is None else speed
        eff_motion = cur["motion"] if motion is None else motion
        eff_chroma = cur["chroma"] if chroma is None else chroma
        new_style = build_style_block(eff_speed, eff_motion, eff_chroma, tile_w=tile_w, tile_h=tile_h)
        txt, n = re.subn(r"  <style>.*?</style>", lambda _m: new_style, txt, count=1, flags=re.S)
        if n != 1:
            raise RuntimeError(f"Could not find <style> block in {path}")

        if is_v26:
            # Overscan (-40, 2000) covers +-38px sway in rise/fall/breathe; exact (0, 1920) tiles seamlessly in diagonal/parallax-4d/still
            use_overscan = eff_motion in ("rise", "fall", "breathe")
            img_x, img_w = (-40, 2000) if use_overscan else (0, tile_w)
            for lid in (1, 2, 3, 4):
                txt = re.sub(
                    rf'(<image id="w{lid}" href="[^"]+") x="-?\d+" y="0" width="\d+" height="{tile_h}"',
                    rf'\1 x="{img_x}" y="0" width="{img_w}" height="{tile_h}"',
                    txt,
                    count=1,
                )
                uses = layer_use_nodes(eff_motion, lid, tile_w=tile_w, tile_h=tile_h)
                txt = re.sub(
                    rf'<g class="r{lid}">.*?</g>',
                    f'<g class="r{lid}">{uses}</g>',
                    txt,
                    count=1,
                    flags=re.S,
                )
        else:
            # Legacy v2.5.0 <pattern> bounds
            for lid in (1, 2, 3, 4):
                rx, ry, rw, rh = layer_rect_bounds(eff_motion, lid, 1920, 1080, tile_w, tile_h)
                txt = re.sub(
                    rf'<rect x="-?\d+" y="-?\d+" width="\d+" height="\d+" fill="url\(#pat-{lid}\)"/>',
                    f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" fill="url(#pat-{lid})"/>',
                    txt,
                    count=1,
                )

    if intensity is not None or opacity_override is not None or hue is not None or saturate is not None:
        if intensity is not None:
            op_preset, sat_preset = INTENSITY_PRESETS[intensity]
            eff_op = op_preset if opacity_override is None else opacity_override
            eff_sat = sat_preset if saturate is None else saturate * sat_preset
        else:
            eff_op = cur["opacity"] if opacity_override is None else opacity_override
            eff_sat = cur["saturate"] if saturate is None else saturate
        eff_op = max(0.10, min(1.00, eff_op))
        eff_hue = cur["hue"] if hue is None else hue

        filters = []
        if abs(eff_hue) > 0.01:
            filters.append(f"hue-rotate({eff_hue:.1f}deg)")
        if abs(eff_sat - 1.0) > 0.01:
            filters.append(f"saturate({eff_sat:.2f})")

        op_attr = f' opacity="{eff_op:.2f}"' if eff_op < 0.999 else ""
        if is_v26:
            # Zero-saveLayer source-over: only emit style="filter:..." when hue/saturate are actually non-default!
            style_attr = f' style="filter:{" ".join(filters)}"' if filters else ""
            replacement = f'<g class="wash-stage"{style_attr}{op_attr}>'
            pattern = r'<g class="wash-stage"(?: style="[^"]*")?(?: opacity="[0-9.]+")?>'
        else:
            blend = "screen" if is_dark else "multiply"
            style_val = f"mix-blend-mode:{blend}"
            if filters:
                style_val += f";filter:{' '.join(filters)}"
            replacement = f'<g class="wash-stage" style="{style_val}"{op_attr}>'
            pattern = r'<g(?: class="wash-stage")? style="mix-blend-mode:(?:screen|multiply)[^"]*"(?: opacity="[0-9.]+")?>'

        txt, n = re.subn(pattern, lambda _m: replacement, txt, count=1)
        if n != 1:
            raise RuntimeError(f"Could not locate wash-stage group in {path}")

    if center_fade is not None:
        if 'id="center-veil-grad"' in txt:
            bm = re.search(r'id="center-veil-grad".*?<stop offset="50%" stop-color="(#[0-9A-Fa-f]{6})"', txt, re.S)
            bg_mid = bm.group(1) if bm else ("#0B111E" if is_dark else "#FBF6EE")
            new_grad = build_center_veil_grad(bg_mid, center_fade)
            txt, n = re.subn(r'    <linearGradient id="center-veil-grad".*?</linearGradient>', lambda _m: new_grad, txt, count=1, flags=re.S)
            if n != 1:
                raise RuntimeError(f"Could not locate center-veil-grad in {path}")
        else:
            new_grad = build_center_fade_grad(center_fade)
            txt, n = re.subn(r'    <linearGradient id="center-fade-grad".*?</linearGradient>', lambda _m: new_grad, txt, count=1, flags=re.S)
            if n != 1:
                raise RuntimeError(f"Could not locate center-fade-grad in {path}")

    if paper is not None:
        if 'class="paper-grain"' in txt:
            op_val = PAPER_OP_V26[paper]
            txt, n = re.subn(
                r'(<rect class="paper-grain" width="\d+" height="\d+" fill="url\(#paper-tooth\)" opacity=")([0-9.]+)("/>)',
                rf"\g<1>{op_val:.2f}\g<3>",
                txt,
                count=1,
            )
            if n != 1:
                raise RuntimeError(f"Could not locate paper-grain rect in {path}")
        else:
            base_default = 0.22 if is_dark else 0.64
            op_base = min(0.96, max(0.02, base_default * PAPER_MULT[paper]))
            op_top = min(0.80, max(0.01, op_base * 0.42))
            paper_blend = "soft-light" if is_dark else "multiply"
            matches = list(re.finditer(
                r'(<rect width="\d+" height="\d+" fill="url\(#paper-tooth\)" opacity=")([0-9.]+)(" style="mix-blend-mode:' + paper_blend + r'"/>)',
                txt,
            ))
            if len(matches) >= 2:
                m2, m1 = matches[1], matches[0]
                txt = txt[:m2.start(2)] + f"{op_top:.2f}" + txt[m2.end(2):]
                txt = txt[:m1.start(2)] + f"{op_base:.2f}" + txt[m1.end(2):]
            elif len(matches) == 1:
                m1 = matches[0]
                txt = txt[:m1.start(2)] + f"{op_base:.2f}" + txt[m1.end(2):]

    raw = txt.encode("utf-8")
    if len(raw) > 512 * 1024:
        raise RuntimeError(f"Tuned SVG exceeds 512 KiB limit: {path}")
    ET.fromstring(txt)
    with open(path, "w", encoding="utf-8") as f:
        f.write(txt)

    # Optionally tune Home/Chat surface opacity in theme JSON
    if home_op is not None or chat_op is not None:
        tj = theme_json_for_prefix(prefix)
        if tj:
            with open(tj, encoding="utf-8") as f:
                data = json.load(f)
            wp = data.setdefault("wallpapers", {})
            if home_op is not None and "home" in wp:
                wp["home"]["opacity"] = round(max(0.10, min(1.00, home_op)), 2)
            if chat_op is not None and "chat" in wp:
                wp["chat"]["opacity"] = round(max(0.10, min(1.00, chat_op)), 2)
            with open(tj, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                f.write("\n")

    return len(raw)


def main():
    p = argparse.ArgumentParser(description="Instant zero-dependency tuner for Lavis Aquarelle v2.6.0 themes.")
    p.add_argument("--theme", nargs="*", default=["all"], help="Collection slug(s) or 'all'")
    p.add_argument("--mode", choices=["dark", "light", "both"], default="both")
    p.add_argument("--profile", choices=sorted(PROFILES.keys()), default=None, help="Apply a curated preset profile")
    p.add_argument("--speed", type=float, default=None, help="Flow speed multiplier (default: 0.67)")
    p.add_argument("--motion", choices=["rise", "fall", "diagonal", "parallax-4d", "breathe", "still"], default=None)
    p.add_argument("--chroma", choices=["on", "off"], default=None, help="Subtle 56s ambient chromatic breathing")
    p.add_argument("--intensity", choices=["subtle", "balanced", "vivid"], default=None)
    p.add_argument("--opacity", type=float, default=None, help="Explicit wash opacity override (0.10..1.00)")
    p.add_argument("--home-opacity", type=float, default=None, help="Home wallpaper surface opacity (0.10..1.00)")
    p.add_argument("--chat-opacity", type=float, default=None, help="Chat wallpaper surface opacity (0.10..1.00)")
    p.add_argument("--paper", choices=["smooth", "fine", "rough"], default=None)
    p.add_argument("--hue", type=float, default=None, help="Hue rotation in degrees (-180..180)")
    p.add_argument("--saturate", type=float, default=None, help="Saturation multiplier (e.g. 0.85..1.25)")
    p.add_argument("--center-fade", type=float, default=None, help="Progressive center transparency (0.0=uniform, 0.88=default whisper, 1.0=clear center)")
    p.add_argument("--save-preset", metavar="FILE", help="Save current theme settings to a portable JSON preset file")
    p.add_argument("--load-preset", metavar="FILE", help="Apply settings from a saved JSON preset file")
    p.add_argument("--reset", action="store_true", help="Restore default v2.6.0 settings")
    p.add_argument("--status", action="store_true", help="Inspect current tuning state of matching themes")
    p.add_argument("--list", action="store_true", help="List available unified theme assets")
    args = p.parse_args()

    targets = resolve_targets(args.theme, args.mode)
    if not targets:
        print("No matching Lavis Aquarelle SVG assets found.", file=sys.stderr)
        sys.exit(1)

    if args.list:
        for _pref, fp, _dk in targets:
            print(f"  {os.path.basename(fp):28s} ({os.path.getsize(fp)/1024:5.1f} KiB)")
        return

    if args.status:
        for pref, fp, dk in targets:
            with open(fp, encoding="utf-8") as f:
                st = parse_current_state(f.read(), dk, pref)
            print(
                f"  {os.path.basename(fp):26s} "
                f"motion={st['motion']:11s} speed={st['speed']:4.2f}x chroma={st['chroma']:3s} "
                f"op={st['opacity']:.2f} hue={st['hue']:+5.1f}deg sat={st['saturate']:.2f} "
                f"paper={st['paper']:6s} cfade={st['center_fade']:.2f} home={st['home_opacity']:.2f} chat={st['chat_opacity']:.2f} "
                f"({os.path.getsize(fp)/1024:5.1f} KiB)"
            )
        return

    if args.load_preset:
        in_p = os.path.expanduser(args.load_preset)
        with open(in_p, encoding="utf-8") as f:
            preset = json.load(f).get("themes", {})
        applied = 0
        for pref, fp, dk in targets:
            if pref not in preset:
                continue
            st = preset[pref]
            sz = tune_theme(
                pref, fp, dk,
                st.get("speed"), st.get("motion"), st.get("chroma"),
                None, st.get("opacity"), st.get("paper"),
                st.get("hue"), st.get("saturate"), st.get("center_fade"),
                st.get("home_opacity"), st.get("chat_opacity"),
            )
            print(f"  loaded {os.path.basename(fp):26s} ({sz/1024:5.1f} KiB)")
            applied += 1
        print(f"Applied preset from {in_p} ({applied} theme(s))")
        return

    speed, motion, chroma = args.speed, args.motion, args.chroma
    intensity, opacity, paper = args.intensity, args.opacity, args.paper
    hue, saturate, center_fade = args.hue, args.saturate, args.center_fade
    home_op, chat_op = args.home_opacity, args.chat_opacity

    if args.reset:
        prof = PROFILES["default"]
        speed, motion, chroma = prof["speed"], prof["motion"], prof["chroma"]
        intensity, opacity, paper, center_fade = prof["intensity"], None, prof["paper"], prof["center_fade"]
        hue, saturate = 0.0, 1.0
        home_op = 1.0
        for pref, fp, dk in targets:
            default_chat_op = 0.86 if dk else 0.90
            sz = tune_theme(pref, fp, dk, speed, motion, chroma, intensity, opacity, paper, hue, saturate, center_fade, home_op, default_chat_op)
            print(f"  reset {os.path.basename(fp):27s} ({sz/1024:5.1f} KiB)")
    else:
        if args.profile:
            prof = PROFILES[args.profile]
            speed = prof["speed"] if speed is None else speed
            motion = prof["motion"] if motion is None else motion
            chroma = prof["chroma"] if chroma is None else chroma
            intensity = prof["intensity"] if intensity is None else intensity
            paper = prof["paper"] if paper is None else paper
            center_fade = prof["center_fade"] if center_fade is None else center_fade
            home_op = prof["home_opacity"] if home_op is None else home_op
            chat_op = prof["chat_opacity"] if chat_op is None else chat_op

        has_edits = any(v is not None for v in (speed, motion, chroma, intensity, opacity, paper, hue, saturate, center_fade, home_op, chat_op))
        if not has_edits and not args.save_preset:
            p.print_help()
            return

        if has_edits:
            for pref, fp, dk in targets:
                eff_chat_op = chat_op
                if args.profile == "default" and eff_chat_op is None:
                    eff_chat_op = 0.86 if dk else 0.90
                sz = tune_theme(pref, fp, dk, speed, motion, chroma, intensity, opacity, paper, hue, saturate, center_fade, home_op, eff_chat_op)
                print(f"  tuned {os.path.basename(fp):27s} ({sz/1024:5.1f} KiB)")

    if args.save_preset:
        snapshot = {}
        for pref, fp, dk in targets:
            with open(fp, encoding="utf-8") as f:
                snapshot[pref] = parse_current_state(f.read(), dk, pref)
        out_p = os.path.expanduser(args.save_preset)
        os.makedirs(os.path.dirname(os.path.abspath(out_p)), exist_ok=True)
        with open(out_p, "w", encoding="utf-8") as f:
            json.dump({"version": "2.6.0", "themes": snapshot}, f, indent=2)
            f.write("\n")
        print(f"Saved preset for {len(snapshot)} theme(s) -> {out_p}")


if __name__ == "__main__":
    main()
