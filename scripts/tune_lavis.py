#!/usr/bin/env python3
"""
Lavis Aquarelle — Zero-Dependency Instant Theme Tuner (Python stdlib only)

Instantly tunes speed, flow direction (rise/fall/breathe/still), wash intensity,
cold-press paper tooth (smooth/fine/rough), and hue/saturation shifts across any
subset of Lavis Aquarelle SVG wallpapers in < 0.1s without regenerating assets.

All edits are cumulative: changing --motion preserves your current --speed, and
changing --hue preserves your current --intensity/--opacity.

Usage examples:
  python3 scripts/tune_lavis.py --status
  python3 scripts/tune_lavis.py --speed 1.0 --motion breathe
  python3 scripts/tune_lavis.py --theme aquarelle --surface chat --intensity subtle
  python3 scripts/tune_lavis.py --theme sakura --paper rough --hue 15 --saturate 1.15
  python3 scripts/tune_lavis.py --reset
"""

import argparse
import glob
import os
import re
import sys
import xml.etree.ElementTree as ET

PLUGIN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS_DIR = os.path.join(PLUGIN_DIR, "assets")

# Map friendly collection slugs to asset filename stems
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

PAPER_MULT = {"smooth": 0.25, "fine": 1.00, "rough": 1.45}
INTENSITY_PRESETS = {
    "subtle": (0.58, 0.95),    # (opacity, saturate)
    "balanced": (1.00, 1.00),
    "vivid": (1.00, 1.22),
}


def resolve_targets(themes, mode, surface):
    if not themes or "all" in themes:
        # Discover all home-*.svg / chat-*.svg assets automatically (supports user-created palettes!)
        stems = set()
        for path in glob.glob(os.path.join(ASSETS_DIR, "home-*.svg")):
            stems.add(os.path.basename(path)[len("home-"):-len(".svg")])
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
                # Support custom slug names added by users
                if mode in ("dark", "both"):
                    prefixes.append(f"{t_low}-nuit")
                if mode in ("light", "both"):
                    prefixes.append(f"{t_low}-jour")

    # Apply mode filter when 'all' was used
    filtered = []
    for p in prefixes:
        is_dark = p.endswith("nuit") or p.endswith("dark")
        if mode == "dark" and not is_dark:
            continue
        if mode == "light" and is_dark:
            continue
        filtered.append(p)

    surfs = ["home", "chat"] if surface == "both" else [surface]
    paths = []
    for p in filtered:
        for s in surfs:
            fp = os.path.join(ASSETS_DIR, f"{s}-{p}.svg")
            if os.path.exists(fp):
                paths.append((fp, s == "home", p.endswith("nuit") or p.endswith("dark")))
    return paths


def parse_current_state(txt, is_home, is_dark):
    """Read current motion, speed, opacity, hue, saturate, and paper grain directly from an SVG."""
    state = {
        "speed": 2.0,
        "motion": "rise",
        "opacity": 1.0,
        "hue": 0.0,
        "saturate": 1.0,
        "paper": "fine",
    }

    # 1. Motion & speed (prefer explicit comment metadata if present, else infer from CSS keyframes)
    meta_m = re.search(r"/\*\s*lavis:\s*speed=([0-9.]+)\s+motion=(\w+)\s*\*/", txt)
    if meta_m:
        state["speed"] = float(meta_m.group(1))
        state["motion"] = meta_m.group(2)
    else:
        if ".paper-rise, .r1, .r2, .r3, .r4, .s1, .s2, .s3, .s4 { animation: none; }" in txt:
            state["motion"] = "still"
        elif "from { transform: translateY(-1024px); } to { transform: translateY(0px); }" in txt:
            state["motion"] = "fall"
        elif "50% { transform: translateY(-304px); }" in txt:
            state["motion"] = "breathe"
        else:
            state["motion"] = "rise"

        r1_m = re.search(r"\.r1\s*\{\s*animation:\s*riseWash\s+([0-9.]+)s", txt)
        if r1_m:
            dur = float(r1_m.group(1))
            if state["motion"] == "breathe":
                dur /= 1.15
            if dur > 0.01:
                state["speed"] = round(2.0 * 16.5 / dur, 2)

    # 2. Wash group opacity, hue-rotate, saturate
    g_m = re.search(
        r'  <g style="mix-blend-mode:(?:screen|multiply)(?:;filter:([^"]+))?"(?: opacity="([0-9.]+)")?>',
        txt,
    )
    if g_m:
        filt = g_m.group(1) or ""
        op_s = g_m.group(2)
        if op_s is not None:
            state["opacity"] = float(op_s)
        hue_m = re.search(r"hue-rotate\(([+-]?[0-9.]+)deg\)", filt)
        if hue_m:
            state["hue"] = float(hue_m.group(1))
        sat_m = re.search(r"saturate\(([0-9.]+)\)", filt)
        if sat_m:
            state["saturate"] = float(sat_m.group(1))

    # 3. Paper tooth preset
    paper_blend = "soft-light" if is_dark else "multiply"
    pm = re.search(
        r'<rect width="\d+" height="\d+" fill="url\(#paper-tooth\)" opacity="([0-9.]+)" style="mix-blend-mode:'
        + paper_blend + r'"/>',
        txt,
    )
    if pm:
        cur_op = float(pm.group(1))
        base_default = (0.24 if is_home else 0.18) if is_dark else (0.70 if is_home else 0.52)
        ratio = cur_op / max(base_default, 1e-4)
        state["paper"] = min(PAPER_MULT, key=lambda k: abs(PAPER_MULT[k] - ratio))

    return state


def build_style_block(speed, motion):
    sp = max(speed, 0.15) / 2.0
    d_paper = 4.5 / sp
    d_r = [16.5 / sp, 19.5 / sp, 14.0 / sp, 22.0 / sp]
    d_s = [11.5 / sp, 14.5 / sp, 18.5 / sp, 21.5 / sp]
    meta = f"/* lavis: speed={speed:.2f} motion={motion} */"

    if motion == "still":
        return f"""  <style>
    {meta}
    .paper-rise, .r1, .r2, .r3, .r4, .s1, .s2, .s3, .s4 {{ animation: none; }}
    .r1 {{ transform: translateY(-180px); }}
    .r2 {{ transform: translateY(-420px); }}
    .r3 {{ transform: translateY(-310px); }}
    .r4 {{ transform: translateY(-560px); }}
  </style>"""

    if motion == "fall":
        kf_paper = "@keyframes risePaper { from { transform: translateY(-256px); } to { transform: translateY(0px); } }"
        kf_wash = "@keyframes riseWash { from { transform: translateY(-1024px); } to { transform: translateY(0px); } }"
        anim_paper = f"risePaper {d_paper:.2f}s linear infinite"
        anim_r = [f"riseWash {d:.2f}s linear {off} infinite" for d, off in zip(d_r, ["-2.0s", "-7.5s", "-4.2s", "-11.0s"])]
    elif motion == "breathe":
        kf_paper = "@keyframes risePaper { 0%, 100% { transform: translateY(0px); } 50% { transform: translateY(0px); } }"
        kf_wash = (
            "@keyframes riseWash { "
            "0%, 100% { transform: translateY(-240px); } "
            "50% { transform: translateY(-304px); } }"
        )
        anim_paper = "none"
        anim_r = [f"riseWash {d * 1.15:.2f}s ease-in-out {off} infinite" for d, off in zip(d_r, ["-2.0s", "-7.5s", "-4.2s", "-11.0s"])]
    else:  # rise (default)
        kf_paper = "@keyframes risePaper { from { transform: translateY(0px); } to { transform: translateY(-256px); } }"
        kf_wash = "@keyframes riseWash { from { transform: translateY(0px); } to { transform: translateY(-1024px); } }"
        anim_paper = f"risePaper {d_paper:.2f}s linear infinite"
        anim_r = [f"riseWash {d:.2f}s linear {off} infinite" for d, off in zip(d_r, ["-2.0s", "-7.5s", "-4.2s", "-11.0s"])]

    return f"""  <style>
    {meta}
    {kf_paper}
    {kf_wash}
    @keyframes sway1 {{ 0%, 100% {{ transform: translateX(0px) scaleX(1.00); }} 50% {{ transform: translateX(36px) scaleX(1.04); }} }}
    @keyframes sway2 {{ 0%, 100% {{ transform: translateX(0px) scaleX(1.02); }} 50% {{ transform: translateX(-40px) scaleX(0.97); }} }}
    @keyframes sway3 {{ 0%, 100% {{ transform: translateX(0px) scaleX(0.98); }} 50% {{ transform: translateX(30px) scaleX(1.05); }} }}
    @keyframes sway4 {{ 0%, 100% {{ transform: translateX(0px) scaleX(1.01); }} 50% {{ transform: translateX(-34px) scaleX(0.96); }} }}
    .paper-rise {{ animation: {anim_paper}; }}
    .r1 {{ animation: {anim_r[0]}; }}
    .r2 {{ animation: {anim_r[1]}; }}
    .r3 {{ animation: {anim_r[2]}; }}
    .r4 {{ animation: {anim_r[3]}; }}
    .s1 {{ transform-origin: 50% 50%; animation: sway1 {d_s[0]:.2f}s ease-in-out -2s infinite; }}
    .s2 {{ transform-origin: 50% 50%; animation: sway2 {d_s[1]:.2f}s ease-in-out -5s infinite; }}
    .s3 {{ transform-origin: 50% 50%; animation: sway3 {d_s[2]:.2f}s ease-in-out -8s infinite; }}
    .s4 {{ transform-origin: 50% 50%; animation: sway4 {d_s[3]:.2f}s ease-in-out -11s infinite; }}
    @media (prefers-reduced-motion: reduce) {{
      .paper-rise, .r1, .r2, .r3, .r4, .s1, .s2, .s3, .s4 {{ animation: none !important; }}
    }}
  </style>"""


def tune_svg(path, is_home, is_dark, speed, motion, intensity, opacity_override, paper, hue, saturate):
    txt = open(path, encoding="utf-8").read()
    cur = parse_current_state(txt, is_home, is_dark)

    # 1. Replace <style>...</style> cleanly while preserving untouched speed/motion
    if speed is not None or motion is not None:
        eff_speed = cur["speed"] if speed is None else speed
        eff_motion = cur["motion"] if motion is None else motion
        new_style = build_style_block(eff_speed, eff_motion)
        txt, n = re.subn(r"  <style>.*?</style>", lambda _m: new_style, txt, count=1, flags=re.S)
        if n != 1:
            raise RuntimeError(f"Could not find <style> block in {path}")

    # 2. Update wash container opacity & CSS hue-rotate / saturate filter cumulatively
    if intensity is not None or opacity_override is not None or hue is not None or saturate is not None:
        blend = "screen" if is_dark else "multiply"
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

        style_val = f"mix-blend-mode:{blend}"
        if filters:
            style_val += f";filter:{' '.join(filters)}"
        op_attr = f' opacity="{eff_op:.2f}"' if eff_op < 0.999 else ""
        replacement = f'  <g style="{style_val}"{op_attr}>'

        pattern = r'  <g style="mix-blend-mode:(?:screen|multiply)[^"]*"(?: opacity="[0-9.]+")?>'
        txt, n = re.subn(pattern, lambda _m: replacement, txt, count=1)
        if n != 1:
            raise RuntimeError(f"Could not locate wash blend group in {path}")

    # 3. Update paper tooth intensity (both base layer and top fiber kiss)
    if paper is not None:
        base_default = (0.24 if is_home else 0.18) if is_dark else (0.70 if is_home else 0.52)
        mult = PAPER_MULT[paper]
        op_base = min(0.96, max(0.02, base_default * mult))
        op_top = min(0.80, max(0.01, op_base * 0.45))
        paper_blend = "soft-light" if is_dark else "multiply"

        paper_matches = list(re.finditer(
            r'(<rect width="\d+" height="\d+" fill="url\(#paper-tooth\)" opacity=")([0-9.]+)(" style="mix-blend-mode:' + paper_blend + r'"/>)',
            txt,
        ))
        if len(paper_matches) >= 2:
            m2, m1 = paper_matches[1], paper_matches[0]
            txt = txt[:m2.start(2)] + f"{op_top:.2f}" + txt[m2.end(2):]
            txt = txt[:m1.start(2)] + f"{op_base:.2f}" + txt[m1.end(2):]

    # Verify XML well-formedness and 512 KiB size limit before writing
    raw = txt.encode("utf-8")
    if len(raw) > 512 * 1024:
        raise RuntimeError(f"Tuned SVG exceeds 512 KiB limit: {path}")
    ET.fromstring(txt)

    with open(path, "w", encoding="utf-8") as f:
        f.write(txt)
    return len(raw)


def main():
    p = argparse.ArgumentParser(description="Instant zero-dependency tuner for Lavis Aquarelle themes.")
    p.add_argument("--theme", nargs="*", default=["all"], help="Collection slug(s) or 'all' (e.g. aquarelle, sumie, sakura, boreal, carnet, alphabet)")
    p.add_argument("--mode", choices=["dark", "light", "both"], default="both")
    p.add_argument("--surface", choices=["home", "chat", "both"], default="both")
    p.add_argument("--speed", type=float, default=None, help="Flow speed multiplier (default: 2.0; e.g. 0.5 slow, 1.0 gentle, 2.0 lively, 3.0 fast)")
    p.add_argument("--motion", choices=["rise", "fall", "breathe", "still"], default=None, help="Animation direction/style")
    p.add_argument("--intensity", choices=["subtle", "balanced", "vivid"], default=None, help="Wash presence preset")
    p.add_argument("--opacity", type=float, default=None, help="Explicit wash opacity override (0.10 to 1.00)")
    p.add_argument("--paper", choices=["smooth", "fine", "rough"], default=None, help="Cold-press paper grain texture intensity")
    p.add_argument("--hue", type=float, default=None, help="Hue rotation in degrees (-180 to 180)")
    p.add_argument("--saturate", type=float, default=None, help="Saturation multiplier (e.g. 0.8 softer, 1.25 richer)")
    p.add_argument("--reset", action="store_true", help="Reset target themes to default Lavis Aquarelle settings")
    p.add_argument("--status", action="store_true", help="Inspect current tuning state of matching themes")
    p.add_argument("--list", action="store_true", help="List available theme assets")
    args = p.parse_args()

    targets = resolve_targets(args.theme, args.mode, args.surface)
    if not targets:
        print("No matching Lavis Aquarelle SVG assets found.", file=sys.stderr)
        sys.exit(1)

    if args.list:
        for fp, is_home, is_dark in targets:
            print(f"  {os.path.basename(fp):32s} ({os.path.getsize(fp)/1024:5.1f} KiB)")
        return

    if args.status:
        for fp, is_home, is_dark in targets:
            txt = open(fp, encoding="utf-8").read()
            st = parse_current_state(txt, is_home, is_dark)
            print(
                f"  {os.path.basename(fp):28s} "
                f"motion={st['motion']:7s} speed={st['speed']:4.2f}x "
                f"op={st['opacity']:.2f} hue={st['hue']:+5.1f}deg sat={st['saturate']:.2f} "
                f"paper={st['paper']:6s} ({os.path.getsize(fp)/1024:5.1f} KiB)"
            )
        return

    if args.reset:
        speed, motion, intensity, opacity, paper, hue, saturate = 2.0, "rise", "balanced", None, "fine", 0.0, 1.0
    else:
        if all(v is None for v in (args.speed, args.motion, args.intensity, args.opacity, args.paper, args.hue, args.saturate)):
            p.print_help()
            return
        speed, motion, intensity, opacity, paper, hue, saturate = (
            args.speed, args.motion, args.intensity, args.opacity, args.paper, args.hue, args.saturate
        )

    for fp, is_home, is_dark in targets:
        sz = tune_svg(fp, is_home, is_dark, speed, motion, intensity, opacity, paper, hue, saturate)
        print(f"  tuned {os.path.basename(fp):30s} ({sz/1024:5.1f} KiB)")


if __name__ == "__main__":
    main()
