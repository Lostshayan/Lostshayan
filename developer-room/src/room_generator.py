"""Compose The Developer's Room as an animated 16-bit pixel-art SVG."""

from __future__ import annotations

import argparse
import json
import sys
from html import escape
from pathlib import Path
from typing import Any

# Allow running directly as `python3 src/room_generator.py`
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from assets.fonts.pixel_font import truncate_to_width
from assets.sprites.sprites import (
    AKARI_LANTERN,
    BONSAI_PALETTE,
    BONSAI_SPRITE,
    BOOK_ICONS,
    CAT_BREATHE_PATCH,
    CAT_EAR_TWITCH,
    CAT_PALETTE,
    CAT_SLEEP_BASE,
    CAT_STRETCH,
    CAT_TAIL_REST,
    CAT_TAIL_UP,
    COFFEE_MACHINE,
    COFFEE_MACHINE_PALETTE,
    COFFEE_MUG,
    LANTERN_PALETTE,
    MANEKI_NEKO,
    MUG_PALETTE,
    NEKO_PALETTE,
    PLANT_PALETTE,
    POTHOS_POT,
    POTHOS_VINE,
    SLIPPERS,
    SLIPPERS_PALETTE,
    STEAM_FRAME_A,
    STEAM_FRAME_B,
    TROPHY_ICON,
    Z_BIG,
    Z_SMALL,
)
from src.github_data import GitHubData, load_github_data
from src.renderer import PixelLayer, wrap_link
from src.weather import WeatherData, load_weather

CANVAS_W = 320
CANVAS_H = 180
SCALE = 3  # 960 x 540 crisp pixel display


def load_config(config_path: Path) -> dict[str, Any]:
    return json.loads(config_path.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# WINDOW & LIVE WEATHER SCENERY
# ---------------------------------------------------------------------------

def _window_sky_palette(category: str, is_day: bool) -> list[str]:
    """Return 5 sky bands from zenith (top) to horizon (bottom)."""
    if category == "thunderstorm":
        return ["#16192c", "#1f243b", "#2a304d", "#363e5c", "#444d69"]
    if category == "rain":
        if is_day:
            return ["#3f5069", "#4f627d", "#627691", "#788ba3", "#8ea0b5"]
        return ["#1b2238", "#232c47", "#2d3957", "#3b4866", "#4b5978"]
    if category == "cloudy":
        if is_day:
            return ["#5d7899", "#728ead", "#8aa4bf", "#a3b9cf", "#bdd0e0"]
        return ["#20263d", "#29314d", "#343e5e", "#414c6e", "#525e80"]
    if category == "partly_cloudy":
        if is_day:
            return ["#3b75b0", "#4f8ec4", "#6ba8d6", "#95c3de", "#f0d3a8"]
        return ["#161d38", "#1f2a4f", "#2b3b69", "#3e4f7d", "#5c668a"]
    if category == "fog":
        if is_day:
            return ["#7d8b99", "#94a2ad", "#abb7bf", "#c2cbd1", "#d6dce0"]
        return ["#242b3b", "#2f384a", "#3d4759", "#4e596b", "#647080"]
    if category == "snow":
        if is_day:
            return ["#6d84a3", "#859cba", "#a2b5cf", "#c2d0e0", "#e3ecf5"]
        return ["#1b243b", "#27334f", "#384666", "#4d5c7d", "#697999"]
    # Clear
    if is_day:
        return ["#2e6fb0", "#478dc9", "#69addb", "#99cfe6", "#fae1b4"]
    return ["#11152b", "#182040", "#222e59", "#324170", "#4d4c7a"]


def _draw_cloud(layer: PixelLayer, x: int, y: int, w: int, main: str, shade: str, hi: str) -> None:
    layer.rect(x + 2, y, max(2, w - 4), 2, hi)
    layer.rect(x, y + 2, w, 3, main)
    layer.rect(x + 1, y + 4, max(2, w - 2), 1, shade)
    if w >= 12:
        layer.rect(x + 4, y - 1, w - 9, 1, hi)


def _draw_weather_icon(layer: PixelLayer, x: int, y: int, weather: WeatherData) -> None:
    cat = weather.category
    if cat == "clear":
        if weather.is_day:
            layer.circle_filled(x + 3, y + 3, 2, "#ffd966")
            layer.px(x + 3, y, "#ffe99c")
            layer.px(x + 3, y + 6, "#ffe99c")
            layer.px(x, y + 3, "#ffe99c")
            layer.px(x + 6, y + 3, "#ffe99c")
        else:
            layer.circle_filled(x + 3, y + 3, 2, "#f7e8b2")
            layer.px(x + 4, y + 2, "#24191e")
            layer.px(x + 5, y + 2, "#24191e")
            layer.px(x + 4, y + 3, "#24191e")
    elif cat in ("partly_cloudy", "cloudy", "fog"):
        layer.rect(x + 1, y + 3, 5, 2, "#b8c7d9")
        layer.rect(x + 2, y + 2, 3, 1, "#dce6f2")
        if cat == "partly_cloudy" and weather.is_day:
            layer.rect(x + 4, y, 2, 2, "#ffd966")
    elif cat == "rain":
        layer.rect(x + 1, y + 1, 5, 2, "#9bb0c9")
        layer.rect(x + 2, y, 3, 1, "#c4d3e6")
        layer.px(x + 2, y + 4, "#6ec2f5")
        layer.px(x + 4, y + 5, "#6ec2f5")
        layer.px(x + 5, y + 4, "#6ec2f5")
    elif cat == "thunderstorm":
        layer.rect(x + 1, y + 1, 5, 2, "#7f8fa8")
        layer.px(x + 3, y + 3, "#ffd45c")
        layer.px(x + 2, y + 4, "#ffd45c")
        layer.px(x + 4, y + 4, "#ffd45c")
        layer.px(x + 3, y + 5, "#ffd45c")
    elif cat == "snow":
        layer.rect(x + 1, y + 1, 5, 2, "#c8d6e8")
        layer.px(x + 2, y + 4, "#f0f7ff")
        layer.px(x + 5, y + 4, "#f0f7ff")
        layer.px(x + 3, y + 5, "#f0f7ff")


def build_window_weather_svg(weather: WeatherData) -> tuple[str, str]:
    """Return (clipped sky+scenery SVG, window light beam overlay SVG)."""
    wx, wy, ww, wh = 24, 21, 70, 46
    sky = PixelLayer(CANVAS_W, CANVAS_H, name="window-sky")
    bands = _window_sky_palette(weather.category, weather.is_day)
    band_h = [8, 9, 9, 10, 10]
    cy = wy
    for idx, col in enumerate(bands):
        bh = band_h[idx]
        sky.rect(wx, cy, ww, bh, col)
        if idx < len(bands) - 1:
            next_col = bands[idx + 1]
            for xx in range(wx, wx + ww, 2):
                sky.px(xx, cy + bh - 1, next_col)
        cy += bh

    # Celestial halo on separate translucent layer so it blends cleanly over sky!
    celestial_halo = PixelLayer(CANVAS_W, CANVAS_H, name="window-celestial-halo")
    celestial = PixelLayer(CANVAS_W, CANVAS_H, name="window-celestial")
    if weather.category in ("clear", "partly_cloudy"):
        if weather.is_day:
            sx, sy = wx + 52, wy + 11
            celestial_halo.circle_filled(sx, sy, 8, "#ffe9a8", alpha=0.18)
            celestial_halo.circle_filled(sx, sy, 6, "#fff0bd", alpha=0.25)
            celestial.circle_filled(sx, sy, 4, "#ffd56b")
            celestial.circle_filled(sx, sy, 3, "#fff4c2")
            celestial.px(sx - 1, sy - 1, "#ffffff")
        else:
            mx, my = wx + 52, wy + 11
            celestial_halo.circle_filled(mx, my, 8, "#dce5ff", alpha=0.10)
            celestial_halo.circle_filled(mx, my, 6, "#e8eeff", alpha=0.16)
            celestial.circle_filled(mx, my, 4, "#f5e8ba")
            celestial.circle_filled(mx + 1, my - 1, 3, bands[1])
            celestial.px(mx - 2, my - 1, "#fff9e0")

    # Distant Guwahati / Nilachal hills + Brahmaputra river shimmer
    hills = PixelLayer(CANVAS_W, CANVAS_H, name="window-hills")
    if weather.is_day and weather.category not in ("rain", "thunderstorm"):
        far_hill = "#4f6f7a"
        near_hill = "#33524d"
        river_col = "#6fa4c4"
        river_shimmer = "#d6ecf7"
        tree_col = "#243b36"
    else:
        far_hill = "#222942"
        near_hill = "#161d30"
        river_col = "#283959"
        river_shimmer = "#7a9cc7"
        tree_col = "#121726"

    far_profile = [
        14, 14, 13, 13, 12, 11, 11, 10, 9, 9, 10, 10, 11, 12, 13, 13,
        14, 14, 15, 14, 13, 12, 11, 10, 10, 9, 9, 8, 8, 9, 10, 11,
        12, 13, 14, 15, 15, 14, 13, 13, 12, 11, 11, 12, 13, 14, 14, 13,
        12, 11, 11, 10, 10, 11, 12, 13, 13, 14, 14, 15, 15, 14, 13, 13,
        12, 12, 13, 13, 14, 14,
    ]
    for i, h_val in enumerate(far_profile[:ww]):
        top = wy + wh - h_val - 7
        hills.rect(wx + i, top, 1, wy + wh - top, far_hill)

    hills.rect(wx, wy + wh - 11, ww, 4, river_col)
    for rx in range(wx + 4, wx + ww - 4, 9):
        hills.hline(rx, wy + wh - 10, 3, river_shimmer)
        hills.hline(rx + 3, wy + wh - 8, 2, river_shimmer)

    for i in range(ww):
        ridge = 7 + ((i * 5 + 3) % 4) if (i % 7 < 4) else 6
        top = wy + wh - ridge
        hills.rect(wx + i, top, 1, ridge, near_hill)
    for tx in (wx + 7, wx + 13, wx + 28, wx + 47, wx + 61):
        hills.rect(tx, wy + wh - 10, 1, 4, tree_col)
        hills.rect(tx - 1, wy + wh - 9, 3, 2, tree_col)

    if not weather.is_day or weather.category in ("thunderstorm", "rain"):
        for lx, ly in (
            (wx + 11, wy + wh - 5),
            (wx + 19, wy + wh - 4),
            (wx + 31, wy + wh - 5),
            (wx + 42, wy + wh - 4),
            (wx + 55, wy + wh - 5),
            (wx + 63, wy + wh - 4),
        ):
            hills.px(lx, ly, "#ffd278")

    # Twinkling stars
    stars_a = PixelLayer(CANVAS_W, CANVAS_H, name="stars-a", css_class="anim-twinkle-a")
    stars_b = PixelLayer(CANVAS_W, CANVAS_H, name="stars-b", css_class="anim-twinkle-b")
    if not weather.is_day and weather.category in ("clear", "partly_cloudy"):
        for sx, sy in (
            (29, 25), (37, 29), (44, 24), (54, 33), (65, 25),
            (72, 35), (86, 26), (48, 39), (32, 38), (62, 41),
        ):
            stars_a.px(sx, sy, "#fff8db")
        for sx, sy in (
            (33, 32), (41, 27), (50, 31), (59, 24), (68, 30),
            (83, 36), (39, 36), (56, 38), (69, 41), (89, 33),
        ):
            stars_b.px(sx, sy, "#cfe0ff")
        stars_a.px(44, 23, "#c4d6ff", 0.65)
        stars_a.px(44, 25, "#c4d6ff", 0.65)
        stars_a.px(43, 24, "#c4d6ff", 0.65)
        stars_a.px(45, 24, "#c4d6ff", 0.65)

    # Clouds
    clouds_a = PixelLayer(CANVAS_W, CANVAS_H, name="clouds-a", css_class="anim-cloud-slow")
    clouds_b = PixelLayer(CANVAS_W, CANVAS_H, name="clouds-b", css_class="anim-cloud-fast")
    if weather.category in ("partly_cloudy", "cloudy", "rain", "thunderstorm", "snow") or (
        weather.category == "clear" and weather.is_day
    ):
        if weather.category == "thunderstorm":
            c_hi, c_main, c_shade = "#5e6a87", "#434c66", "#2c334a"
        elif weather.category == "rain":
            c_hi, c_main, c_shade = (
                ("#b0c0d4", "#8a9cb3", "#64768f")
                if weather.is_day
                else ("#596987", "#3f4d6b", "#2a354d")
            )
        elif weather.is_day:
            c_hi, c_main, c_shade = "#fff8ee", "#e6ecf2", "#bdcada"
        else:
            c_hi, c_main, c_shade = "#6c7b9e", "#4e5b7d", "#36405e"

        if weather.category == "clear" and weather.is_day:
            _draw_cloud(clouds_a, 34, 28, 13, c_main, c_shade, c_hi)
            _draw_cloud(clouds_b, 55, 36, 10, c_main, c_shade, c_hi)
        else:
            _draw_cloud(clouds_a, 24, 25, 19, c_main, c_shade, c_hi)
            _draw_cloud(clouds_a, 54, 29, 18, c_main, c_shade, c_hi)
            _draw_cloud(clouds_b, 35, 34, 16, c_main, c_shade, c_hi)
            if weather.category in ("cloudy", "rain", "thunderstorm"):
                _draw_cloud(clouds_b, 64, 24, 17, c_main, c_shade, c_hi)
                _draw_cloud(clouds_a, 78, 33, 16, c_main, c_shade, c_hi)

    # Fog bands
    fog_svg = ""
    if weather.category == "fog":
        fog = PixelLayer(CANVAS_W, CANVAS_H, name="window-fog", css_class="anim-fog")
        fog.rect(18, 42, 86, 4, "#dce3eb", alpha=0.35)
        fog.rect(12, 50, 92, 5, "#dce3eb", alpha=0.45)
        fog.rect(20, 58, 86, 4, "#e8edf2", alpha=0.35)
        fog_svg = fog.to_svg_group()

    # Raindrops / Snowflakes
    precip_svg = ""
    if weather.category in ("rain", "thunderstorm"):
        drop_col = "#9fd8ff" if not weather.is_day else "#c4ebff"
        drop_a = PixelLayer(CANVAS_W, CANVAS_H, name="rain-a", css_class="anim-rain-a")
        drop_b = PixelLayer(CANVAS_W, CANVAS_H, name="rain-b", css_class="anim-rain-b")
        count = 16 if weather.category == "thunderstorm" else 11
        for i in range(count):
            rx = wx + (i * 7 + 3) % ww
            ry = wy + (i * 11) % wh
            target = drop_a if i % 2 == 0 else drop_b
            target.line(rx, ry, rx - 1, ry + 3, drop_col, alpha=0.82)
            target.line(rx, ry - wh, rx - 1, ry + 3 - wh, drop_col, alpha=0.82)
        splash = PixelLayer(CANVAS_W, CANVAS_H, name="rain-splash", css_class="anim-splash")
        for sx in (31, 44, 53, 67):
            splash.px(sx, 66, "#bce6ff", 0.85)
            splash.px(sx + 2, 65, "#bce6ff", 0.7)
        precip_svg = drop_a.to_svg_group() + "\n" + drop_b.to_svg_group() + "\n" + splash.to_svg_group()
    elif weather.category == "snow":
        snow_a = PixelLayer(CANVAS_W, CANVAS_H, name="snow-a", css_class="anim-snow-a")
        snow_b = PixelLayer(CANVAS_W, CANVAS_H, name="snow-b", css_class="anim-snow-b")
        for i in range(14):
            sx = wx + (i * 9 + 4) % ww
            sy = wy + (i * 7) % wh
            target = snow_a if i % 2 == 0 else snow_b
            target.px(sx, sy, "#f2f8ff", 0.9)
            target.px(sx, sy - wh, "#f2f8ff", 0.9)
        precip_svg = snow_a.to_svg_group() + "\n" + snow_b.to_svg_group()

    lightning_svg = ""
    if weather.category == "thunderstorm":
        flash = PixelLayer(CANVAS_W, CANVAS_H, name="lightning-flash", css_class="anim-lightning")
        flash.rect(wx, wy, ww, wh, "#e8f2ff", alpha=0.85)
        lightning_svg = flash.to_svg_group()

    shooting_svg = ""
    if not weather.is_day and weather.category == "clear":
        ss = PixelLayer(CANVAS_W, CANVAS_H, name="shooting-star", css_class="anim-shooting-star")
        ss.px(32, 24, "#fffbe6")
        ss.px(31, 23, "#c4d8ff", 0.75)
        ss.px(30, 22, "#9cb8f5", 0.45)
        shooting_svg = ss.to_svg_group()

    glare = PixelLayer(CANVAS_W, CANVAS_H, name="window-glare")
    glare.line(30, 23, 26, 29, "#ffffff", alpha=0.07)
    glare.line(34, 23, 27, 34, "#ffffff", alpha=0.05)
    glare.line(66, 23, 62, 29, "#ffffff", alpha=0.06)

    # Diagonal light beam cast softly across bedroom floor & quilt
    beam = PixelLayer(CANVAS_W, CANVAS_H, name="window-beam")
    if weather.category in ("clear", "partly_cloudy"):
        bcol = "#ffe8ad" if weather.is_day else "#9db6eb"
        balpha = 0.08 if weather.is_day else 0.055
        for row in range(44):
            y_cur = 67 + row
            x_start = 26 + int(row * 0.42)
            x_end = 90 + int(row * 0.55)
            fade = max(0.0, balpha * (1.0 - row / 55.0))
            if fade > 0.012:
                beam.hline(x_start, y_cur, x_end - x_start, bcol, alpha=fade)
    elif weather.category in ("rain", "thunderstorm"):
        for row in range(28):
            y_cur = 67 + row
            fade = max(0.0, 0.045 * (1.0 - row / 36.0))
            beam.hline(26 + row // 3, y_cur, 64, "#7ea2cc", alpha=fade)

    inner = "\n".join(
        p
        for p in [
            sky.to_svg_group(),
            celestial_halo.to_svg_group(),
            celestial.to_svg_group(),
            stars_a.to_svg_group(),
            stars_b.to_svg_group(),
            shooting_svg,
            clouds_a.to_svg_group(),
            clouds_b.to_svg_group(),
            hills.to_svg_group(),
            fog_svg,
            precip_svg,
            lightning_svg,
            glare.to_svg_group(),
        ]
        if p
    )
    clipped = f'<g clip-path="url(#window-clip)">\n{inner}\n</g>'
    return clipped, beam.to_svg_group()


# ---------------------------------------------------------------------------
# STATIC ROOM ARCHITECTURE & FURNITURE (100% opaque — zero alpha holes!)
# ---------------------------------------------------------------------------

def _draw_room_shell(base: PixelLayer, shade: PixelLayer, weather: WeatherData) -> None:
    """Draw outer midnight frame, plaster walls, wainscoting, pillars, floor planks, and rug."""
    # Deep midnight outer background
    base.rect(0, 0, CANVAS_W, CANVAS_H, "#120d1a")
    # Outer wood diorama trim
    base.rect_outline(5, 5, CANVAS_W - 10, CANVAS_H - 10, "#241926")
    base.rect(6, 6, CANVAS_W - 12, CANVAS_H - 12, "#36231e")
    base.rect(7, 7, CANVAS_W - 14, CANVAS_H - 14, "#1d1314")

    # Diorama cutaway left & right depth walls
    base.rect(8, 8, 6, 163, "#2b1e21")
    base.rect(8, 8, 5, 100, "#2d2129")
    for y in range(14, 104, 8):
        base.px(10, y, "#382a34")
    base.rect(13, 8, 1, 163, "#1a1114")

    base.rect(306, 8, 6, 163, "#2b1e21")
    base.rect(307, 8, 5, 100, "#2d2129")
    for y in range(16, 104, 8):
        base.px(309, y, "#382a34")
    base.rect(306, 8, 1, 163, "#1a1114")

    # Top ceiling cornice beam
    base.rect(8, 8, 304, 6, "#3b251e")
    base.hline(14, 8, 292, "#5c3b2d")
    base.hline(14, 12, 292, "#291814")
    base.hline(14, 13, 292, "#1c1110")

    # Back wall upper shikkui plaster (smooth warm banded tones + sparse pixel flecks = tiny SVG!)
    base.rect(14, 14, 292, 16, "#3d2f3b")
    base.rect(14, 30, 292, 22, "#463742")
    base.rect(14, 52, 292, 27, "#4f3e49")
    # Subtle dither transitions along band edges only
    for x in range(14, 306, 2):
        base.px(x, 29, "#463742")
        base.px(x + 1, 51, "#4f3e49")
    # Subtle organic plaster texture flecks
    for i in range(0, 290, 17):
        base.px(16 + i, 20 + (i * 3) % 8, "#473744")
        base.px(21 + i, 37 + (i * 5) % 12, "#52414d")
        base.px(18 + i, 60 + (i * 7) % 14, "#594652")

    # Warm ambient plaster bounce near lamp & coffee corner (on shade overlay!)
    shade.circle_filled(212, 74, 42, "#d98d4a", alpha=0.07)
    shade.circle_filled(212, 74, 28, "#f2ab5e", alpha=0.09)
    shade.circle_filled(212, 74, 16, "#ffd17a", alpha=0.11)

    # Subtle cool sky bounce near window (on shade overlay!)
    cool_col = "#7ea6d9" if weather.is_day else "#5b72ad"
    shade.rect(18, 16, 82, 58, cool_col, alpha=0.05)

    # Lower wall cedar wainscoting
    base.rect(14, 79, 292, 29, "#4d3126")
    base.hline(14, 79, 292, "#7d533e")  # chair rail highlight
    base.hline(14, 80, 292, "#613f30")
    base.hline(14, 81, 292, "#362019")
    for wx in range(14, 306, 10):
        base.vline(wx, 82, 23, "#3b241c")
        base.vline(wx + 1, 82, 23, "#5d3c2e")
    # Baseboard
    base.rect(14, 104, 292, 4, "#331e18")
    base.hline(14, 104, 292, "#543528")
    base.hline(14, 107, 292, "#1c1110")

    # Vertical Japanese hashira timber pillars
    for px in (14, 101, 229, 303):
        base.rect(px, 14, 3, 94, "#472c21")
        base.vline(px, 14, 94, "#694433")
        base.vline(px + 2, 14, 94, "#291813")

    # Floorboards (rich solid honey-walnut oak planks — zero alpha holes!)
    plank_colors = ["#5c3d2d", "#523527", "#614130", "#4d3124"]
    plank_hi = ["#704b37", "#664332", "#75503b", "#613e2e"]
    plank_grain = ["#452c20", "#3d261c", "#4a3023", "#382219"]
    plank_y = 108
    row_idx = 0
    while plank_y < 169:
        ph = 7 if row_idx % 2 == 0 else 6
        end_y = min(169, plank_y + ph)
        c_idx = row_idx % len(plank_colors)
        base.rect(14, plank_y, 292, end_y - plank_y, plank_colors[c_idx])
        base.hline(14, plank_y, 292, plank_hi[c_idx])
        base.hline(14, end_y - 1, 292, "#2e1c15")
        offset = (row_idx * 19) % 36
        for jx in range(14 + offset, 306, 36):
            base.vline(jx, plank_y, end_y - plank_y, "#362119")
            if jx + 14 < 304:
                base.hline(jx + 5, plank_y + 2, 6, plank_grain[c_idx])
                base.hline(jx + 17, plank_y + 3, 5, plank_hi[c_idx])
        plank_y = end_y
        row_idx += 1

    # Soft wall-floor contact shadow (on shade overlay!)
    shade.hline(14, 108, 292, "#120a0b", alpha=0.48)
    shade.hline(14, 109, 292, "#120a0b", alpha=0.25)

    # Cutaway floor front cross-section
    base.rect(8, 169, 304, 3, "#2b1a15")
    base.hline(8, 169, 304, "#4f3225")
    base.hline(8, 171, 304, "#170e0e")

    # Woven Japanese tatami/kasuri accent rug under desk
    rx, ry, rw, rh = 72, 144, 152, 20
    shade.rect(rx, ry + 1, rw, rh, "#140b0c", alpha=0.35)
    base.rect(rx + 1, ry + 1, rw - 2, rh - 2, "#8f3f38")
    base.rect(rx + 3, ry + 3, rw - 6, rh - 6, "#e3d4b8")
    base.rect_outline(rx + 4, ry + 4, rw - 8, rh - 8, "#3e5370")
    for dx in range(rx + 12, rx + rw - 14, 18):
        cy = ry + 10
        base.rect(dx - 2, cy, 5, 1, "#3e5370")
        base.rect(dx - 1, cy - 1, 3, 3, "#5a7d68")
        base.px(dx, cy, "#edd095")
    # Rug end fringes
    for fy in range(ry + 2, ry + rh - 2, 2):
        base.px(rx - 1, fy, "#e3d4b8")
        base.px(rx - 2, fy, "#b8a384")
        base.px(rx + rw, fy, "#e3d4b8")
        base.px(rx + rw + 1, fy, "#b8a384")


def _draw_window_frame(base: PixelLayer, shade: PixelLayer, weather: WeatherData) -> None:
    """Draw cedar shoji window frame, sill, and live weather brass/walnut plaque."""
    shade.rect(19, 17, 80, 56, "#140c0d", alpha=0.45)
    base.rect(20, 17, 78, 50, "#5c3b2c")
    base.rect_outline(20, 17, 78, 50, "#2b1a16")
    base.hline(21, 18, 76, "#825740")
    base.rect(23, 20, 72, 46, "#2b1a16")

    # Wooden window sill
    base.rect(18, 67, 82, 4, "#6e4735")
    base.hline(18, 67, 82, "#96664b")
    base.hline(18, 70, 82, "#362019")
    shade.rect(20, 71, 78, 2, "#140c0d", alpha=0.45)

    # Live weather brass/walnut plaque below windowsill
    px, py, pw, ph = 20, 74, 78, 16
    shade.rect(px + 1, py + 1, pw, ph, "#140b0e", alpha=0.45)
    base.rect(px, py, pw, ph, "#2c1c1a")
    base.rect_outline(px, py, pw, ph, "#704a36")
    base.rect_outline(px + 1, py + 1, pw - 2, ph - 2, "#1c1317")
    base.rect(px + 2, py + 2, pw - 4, ph - 4, "#24191e")
    for rx, ry in (
        (px + 1, py + 1),
        (px + pw - 2, py + 1),
        (px + 1, py + ph - 2),
        (px + pw - 2, py + ph - 2),
    ):
        base.px(rx, ry, "#d9a959")

    temp_str = f"{weather.temperature_c:.1f}°C"
    base.text(px + 4, py + 3, "GUWAHATI", "#f2dfc2", spacing=1, compact=True)
    base.text(px + pw - 4, py + 3, temp_str, "#ffd479", spacing=1, compact=True, align="right")
    cond = truncate_to_width(weather.condition, pw - 18, spacing=1, compact=True)
    base.text(px + 4, py + 9, cond, "#9ec5e6", spacing=1, compact=True)
    _draw_weather_icon(base, px + pw - 11, py + 8, weather)


def _draw_window_mullions_and_curtains(layer: PixelLayer) -> None:
    """Mullions, parted curtains, and bonsai rendered cleanly over the weather viewport."""
    layer.rect(58, 21, 2, 46, "#4d3024")
    layer.vline(58, 21, 46, "#754c38")
    layer.rect(24, 43, 70, 2, "#4d3024")
    layer.hline(24, 43, 70, "#754c38")

    # Parted cozy indigo-slate linen curtains
    for side in (0, 1):
        cx = 21 if side == 0 else 89
        for y in range(20, 68):
            w = 6 if y < 38 else (5 if y < 52 else 4)
            sx = cx if side == 0 else (97 - w)
            layer.rect(sx, y, w, 1, "#35485c")
            layer.px(sx + (1 if side == 0 else w - 2), y, "#4f6880")
            layer.px(sx + (w - 1 if side == 0 else 0), y, "#243242")
            if y % 6 == 0:
                layer.px(sx + (2 if side == 0 else 1), y, "#5e7a94")
        ty = 48
        if side == 0:
            layer.rect(21, ty, 5, 2, "#b85c48")
            layer.px(22, ty, "#de8068")
        else:
            layer.rect(92, ty, 5, 2, "#b85c48")
            layer.px(94, ty, "#de8068")

    # Curtain rod + brass finials
    layer.rect(18, 17, 82, 2, "#3a251f")
    layer.hline(18, 17, 82, "#8c6148")
    layer.circle_filled(18, 18, 1, "#d9a959")
    layer.circle_filled(99, 18, 1, "#d9a959")

    # Potted bonsai resting cleanly ON the windowsill in front of curtain!
    layer.sprite(75, 52, BONSAI_SPRITE, BONSAI_PALETTE)


def _draw_bed(layer: PixelLayer, shade: PixelLayer) -> None:
    """Draw cozy elevated Japanese wooden bed with pillow & patchwork quilt."""
    shade.rect(17, 147, 84, 5, "#140b0d", alpha=0.52)

    # Headboard on left wall
    layer.rect(16, 92, 8, 52, "#4f3124")
    layer.rect_outline(16, 92, 8, 52, "#291814")
    layer.vline(17, 94, 48, "#754b38")
    layer.hline(16, 92, 8, "#8c6048")
    for sy in (99, 107, 115):
        layer.hline(18, sy, 4, "#362018")

    # Bed frame back rail
    layer.rect(23, 102, 75, 5, "#5c392a")
    layer.hline(23, 102, 75, "#82553f")
    layer.rect_outline(23, 102, 76, 37, "#291814")

    # Mattress & cream sheet base
    layer.rect(23, 106, 75, 32, "#e8dcc5")
    layer.hline(23, 106, 75, "#fff8eb")
    layer.hline(23, 136, 75, "#c4b297")

    # Plush pillow with soft shading
    layer.rect(24, 107, 17, 19, "#f5ead6")
    layer.rect_outline(24, 107, 17, 19, "#8a755e")
    layer.rect(25, 108, 14, 15, "#fff8eb")
    layer.rect(25, 122, 15, 3, "#d9cbb2")
    layer.hline(26, 115, 12, "#eadcc5")

    # Patchwork sage & terracotta cozy quilt
    qx, qy, qw, qh = 40, 105, 59, 34
    layer.rect(qx, qy, qw, qh, "#4d785e")
    # Folded cream top sheet cuff
    layer.rect(qx, qy, 5, qh, "#f2e7d3")
    layer.vline(qx, qy, qh, "#fff9ed")
    layer.vline(qx + 4, qy, qh, "#c4b195")

    patch_cols = [
        (46, 106, 17, 10, "#5e8f6d", "#6ea17d"),
        (64, 106, 17, 10, "#9e5347", "#b56558"),
        (82, 106, 16, 10, "#466e56", "#568267"),
        (46, 117, 17, 10, "#a8614e", "#bf735f"),
        (64, 117, 17, 10, "#598a68", "#6b9c7a"),
        (82, 117, 16, 10, "#526a8a", "#657fa1"),
        (46, 128, 17, 10, "#446952", "#537d63"),
        (64, 128, 17, 10, "#8c4a40", "#a15a4f"),
        (82, 128, 16, 10, "#5f8c6c", "#71a17e"),
    ]
    for px, py, pw, ph, pcol, phi in patch_cols:
        layer.rect(px, py, pw, ph, pcol)
        layer.hline(px + 1, py, pw - 2, phi)
    for sx in (63, 81):
        for sy in range(106, 138, 2):
            layer.px(sx, sy, "#2f4739")
    for sy in (116, 127):
        for sx in range(46, 98, 2):
            layer.px(sx, sy, "#2f4739")
    layer.rect_outline(qx, qy, qw, qh, "#291a16")
    layer.hline(45, 137, 53, "#365242")

    # Subtle pixel-art contact shadow under cat (drawn inside cat layer below body)
    layer.hline(54, 123, 16, "#365242")

    # Solid cedar bed platform & legs
    layer.rect(16, 139, 84, 7, "#5e3a2a")
    layer.hline(16, 139, 84, "#855740")
    layer.hline(16, 145, 84, "#2e1b15")
    layer.rect(17, 146, 6, 4, "#40261c")
    layer.rect(92, 146, 6, 4, "#40261c")
    layer.rect_outline(16, 139, 84, 7, "#261613")

    # Akari rice-paper lantern beside bed + slippers resting neatly on floorboards
    layer.sprite(19, 145, AKARI_LANTERN, LANTERN_PALETTE)
    layer.sprite(48, 154, SLIPPERS, SLIPPERS_PALETTE)


def _format_top_lang(langs: list[str]) -> str:
    if not langs:
        return "PY"
    raw = langs[0].upper()
    mapping = {
        "JUPYTER NOTEBOOK": "ML/PY",
        "PYTHON": "PY",
        "JAVASCRIPT": "JS",
        "TYPESCRIPT": "TS",
        "HTML": "WEB",
        "CSS": "CSS",
        "C++": "CPP",
        "JAVA": "JAVA",
    }
    return mapping.get(raw, raw[:5])


def _draw_notice_board(layer: PixelLayer, shade: PixelLayer, config: dict[str, Any], gh: GitHubData) -> None:
    """Draw cork notice board with role notes, pushpins, polaroid, and achievements."""
    bx, by, bw, bh = 107, 16, 119, 41
    shade.rect(bx + 1, by + 1, bw, bh, "#140b0e", alpha=0.45)
    layer.rect(bx, by, bw, bh, "#66402f")
    layer.rect_outline(bx, by, bw, bh, "#291814")
    layer.hline(bx + 1, by + 1, bw - 2, "#8f6048")
    # Warm textured cork surface (solid dots, zero alpha holes!)
    layer.rect(bx + 3, by + 3, bw - 6, bh - 6, "#9c704c")
    for cy in range(by + 4, by + bh - 4, 3):
        for cx in range(bx + 4 + (cy % 4), bx + bw - 4, 7):
            layer.px(cx, cy, "#ad8058")
            if cx + 2 < bx + bw - 4:
                layer.px(cx + 2, cy + 1, "#875e3d")
    layer.rect_outline(bx + 3, by + 3, bw - 6, bh - 6, "#6e4b30")

    roles = config.get("notice_board", {}).get("roles", [])
    card_specs = [
        (bx + 5, by + 5, 50, 10),
        (bx + 58, by + 5, 45, 10),
        (bx + 7, by + 17, 48, 10),
        (bx + 58, by + 17, 51, 10),
    ]
    for idx, role in enumerate(roles[:4]):
        cx, cy, cw, ch = card_specs[idx]
        bg = role.get("bg", "#f2e5c9")
        pin = role.get("pin", "#d64e52")
        txt = str(role.get("text", "")).upper()
        layer.rect(cx + 1, cy + 1, cw, ch, "#614129")
        layer.rect(cx, cy, cw, ch, bg)
        layer.hline(cx, cy + ch - 1, cw, "#b5a184")
        # Pushpin
        px = cx + cw // 2
        layer.px(px, cy, pin)
        layer.px(px, cy - 1, pin)
        layer.px(px - 1, cy, pin)
        label = truncate_to_width(txt, cw - 4, spacing=1, compact=True)
        layer.text(cx + cw // 2, cy + 3, label, "#2b1c18", spacing=1, compact=True, align="center")

    # Cute mini polaroid sunset doodle top-right corner
    px, py = bx + 106, by + 5
    layer.rect(px + 1, py + 1, 8, 10, "#614129")
    layer.rect(px, py, 8, 10, "#f5ecd9")
    layer.rect(px + 1, py + 1, 6, 6, "#5d80b0")
    layer.rect(px + 1, py + 4, 6, 3, "#e89268")
    layer.px(px + 3, py + 3, "#fff2a8")
    layer.px(px + 4, py, "#57b07c")

    # Achievements bottom banner strip
    ax, ay, aw, ah = bx + 5, by + 29, bw - 10, 8
    layer.rect(ax + 1, ay + 1, aw, ah, "#614129")
    layer.rect(ax, ay, aw, ah, "#f2e2b8")
    layer.rect_outline(ax, ay, aw, ah, "#b58b43")
    layer.hline(ax + 1, ay + 1, aw - 2, "#fff5db")
    layer.sprite(ax + 3, ay + 1, TROPHY_ICON, {"#": "#c98b24"})
    layer.px(ax + 4, ay + 2, "#ffe082")

    stars_str = f"{gh.total_stars}*" if gh.total_stars > 0 else "0*"
    ach_note = str(config.get("notice_board", {}).get("achievements_note", "")).strip().upper()
    if ach_note:
        ach_text = f"ACHIEV: {ach_note} * {stars_str}"
    else:
        top_lang = _format_top_lang(gh.top_languages)
        ach_text = f"ACHIEV: {gh.public_repos} REPO {stars_str} {top_lang}"
    ach_text = truncate_to_width(ach_text, aw - 13, spacing=1, compact=True)
    layer.text(ax + 11, ay + 2, ach_text, "#3d2614", spacing=1, compact=True)


def _draw_desk_and_computer(layer: PixelLayer, shade: PixelLayer, gh: GitHubData) -> str:
    """Draw walnut desk, monitor with live GitHub info, peripherals, coffee corner, and chair."""
    shade.rect(108, 137, 117, 4, "#140b0c", alpha=0.45)

    # Left drawer pedestal
    layer.rect(109, 106, 26, 32, "#4f3124")
    layer.rect_outline(109, 106, 26, 32, "#241512")
    for dy in (109, 118, 127):
        layer.rect(111, dy, 22, 8, "#633f2e")
        layer.rect_outline(111, dy, 22, 8, "#382119")
        layer.hline(119, dy + 3, 6, "#d9a959")
        layer.px(119, dy + 3, "#ffe4a1")

    # Right open coffee storage shelf pedestal
    layer.rect(198, 106, 26, 32, "#4f3124")
    layer.rect_outline(198, 106, 26, 32, "#241512")
    layer.rect(200, 108, 22, 13, "#362018")
    layer.rect(200, 123, 22, 13, "#362018")
    # Coffee bean tin & jar
    layer.rect(203, 113, 7, 8, "#3d6b5e")
    layer.rect_outline(203, 113, 7, 8, "#1f302b")
    layer.hline(204, 113, 5, "#8cb5a7")
    layer.rect(204, 116, 5, 2, "#f2e5c9")
    layer.rect(213, 115, 6, 6, "#8c5338")
    layer.rect_outline(213, 115, 6, 6, "#2b1a16")
    layer.hline(214, 115, 4, "#e0c8a8")
    # Lower shelf bowls & box
    layer.rect(203, 131, 8, 5, "#dfd0b8")
    layer.rect_outline(203, 131, 8, 5, "#6e5847")
    layer.hline(204, 133, 6, "#b5614a")
    layer.rect(213, 129, 7, 7, "#c99755")
    layer.rect_outline(213, 129, 7, 7, "#593b1d")

    # Dark back modesty panel under desk
    layer.rect(135, 106, 63, 21, "#291815")

    # Cozy study chair
    cx, cy = 152, 115
    shade.rect(cx + 3, cy + 29, 20, 3, "#140b0c", alpha=0.4)
    layer.rect(cx + 12, cy + 22, 2, 7, "#3b3a40")
    layer.hline(cx + 5, cy + 28, 16, "#2e2d33")
    layer.px(cx + 5, cy + 29, "#1c1b21")
    layer.px(cx + 13, cy + 29, "#1c1b21")
    layer.px(cx + 20, cy + 29, "#1c1b21")
    layer.rect(cx + 2, cy + 16, 22, 6, "#466e59")
    layer.rect_outline(cx + 2, cy + 16, 22, 6, "#24332a")
    layer.hline(cx + 4, cy + 17, 18, "#6a9978")
    layer.rect(cx + 3, cy, 20, 14, "#6b4330")
    layer.rect_outline(cx + 3, cy, 20, 14, "#291814")
    layer.rect(cx + 5, cy + 2, 16, 10, "#4f7a62")
    layer.hline(cx + 6, cy + 3, 14, "#74a382")
    layer.rect(cx, cy + 10, 3, 7, "#593627")
    layer.rect(cx + 23, cy + 10, 3, 7, "#593627")

    # Wide walnut desktop surface
    layer.rect(105, 96, 122, 8, "#754c38")
    layer.rect(105, 103, 122, 4, "#4d3022")
    layer.hline(106, 96, 120, "#99694f")
    layer.rect_outline(105, 96, 122, 11, "#261613")

    # Sage desk mat
    layer.rect(110, 97, 68, 6, "#2e473f")
    layer.rect_outline(110, 97, 68, 6, "#1f302b")
    layer.hline(111, 98, 66, "#3b594f")

    # Mechanical keyboard with coral ESC key
    kx, ky = 115, 98
    layer.rect(kx, ky, 45, 4, "#241d24")
    layer.hline(kx + 1, ky + 1, 43, "#d9cfc0")
    for rx in range(kx + 2, kx + 43, 3):
        layer.px(rx, ky + 1, "#8c8279")
        layer.px(rx + 1, ky + 2, "#8c8279")
    layer.px(kx + 1, ky + 1, "#d96b59")
    layer.hline(kx + 15, ky + 2, 11, "#ebe1d1")

    # Wireless mouse
    layer.rect(164, 98, 6, 4, "#dfd5c5")
    layer.rect_outline(164, 98, 6, 4, "#332928")
    layer.px(166, 99, "#877a6e")

    # Wooden pen cup
    layer.rect(175, 92, 6, 6, "#8c5d40")
    layer.rect_outline(175, 92, 6, 6, "#2b1a16")
    layer.vline(176, 89, 3, "#d95b5b")
    layer.vline(178, 88, 4, "#5999c9")
    layer.vline(180, 90, 2, "#ffd166")

    # ------------------------------------------------------------------
    # COMPUTER MONITOR (big, super legible, crisp solid CRT backing!)
    # ------------------------------------------------------------------
    mx, my, mw, mh = 107, 59, 78, 37
    layer.rect(136, 94, 20, 4, "#3b2c2e")
    layer.rect_outline(136, 94, 20, 4, "#1e161a")
    layer.hline(137, 95, 18, "#634c4e")
    layer.rect(142, 91, 8, 4, "#3b2c2e")

    shade.rect(mx + 1, my + 1, mw, mh, "#120c0e", alpha=0.45)
    layer.rect(mx, my, mw, mh, "#3b3036")
    layer.rect_outline(mx, my, mw, mh, "#1c151a")
    layer.hline(mx + 1, my + 1, mw - 2, "#63545c")
    layer.vline(mx + 1, my + 1, mh - 2, "#52454c")
    layer.px(mx + mw - 5, my + mh - 2, "#6ce6a1")
    layer.px(mx + mw - 9, my + mh - 2, "#73656b")
    layer.px(mx + mw - 12, my + mh - 2, "#73656b")

    # Inner phosphor screen (71 x 29 px!) — 100% solid background, subtle dark scanlines
    sx, sy, sw, sh = mx + 3, my + 3, mw - 6, mh - 8
    layer.rect(sx, sy, sw, sh, "#0e1a1f")
    for sly in range(sy + 8, sy + sh, 2):
        layer.hline(sx, sly, sw, "#122126")
    # Header bar
    layer.rect(sx, sy, sw, 7, "#1a3036")
    layer.hline(sx, sy + 7, sw, "#2b4f52")

    # Subtle monitor glow spill onto keyboard/desk mat
    shade.rect(sx, sy, sw, sh, "#6ce6a1", alpha=0.04)

    # Line 1: GitHub Username
    user_label = truncate_to_width(gh.username.upper(), sw - 13, spacing=1, compact=True)
    layer.px(sx + 2, sy + 3, "#6be69e")
    layer.text(sx + 5, sy + 1, user_label, "#9cf0be", spacing=1, compact=True)

    # Line 2: Public Repos & Contributions
    ctr_val = str(gh.total_contributions) if gh.total_contributions is not None else "--"
    layer.text(sx + 2, sy + 9, f"REPO:{gh.public_repos}", "#ffd479", spacing=1, compact=True)
    layer.text(sx + sw - 2, sy + 9, f"CTR:{ctr_val}", "#78ccf0", spacing=1, compact=True, align="right")

    # Line 3: Latest Public Repo (padded neatly inside screen)
    last_repo_name = gh.latest_repo.name.upper() if gh.latest_repo else "NONE"
    repo_line = truncate_to_width(f"TOP:{last_repo_name}", sw - 6, spacing=1, compact=True)
    layer.text(sx + 2, sy + 15, repo_line, "#e0f7eb", spacing=1, compact=True)

    # Line 4: Latest Commit SHA & Date
    if gh.latest_commit:
        cmt_line = f"CMT:{gh.latest_commit.sha.upper()} {gh.latest_commit.date}"
    else:
        cmt_line = "CMT:NO RECENT"
    cmt_line = truncate_to_width(cmt_line, sw - 4, spacing=1, compact=True)
    layer.text(sx + 2, sy + 21, cmt_line, "#b0d4c9", spacing=1, compact=True)

    # Bottom mini GitHub contribution heatmap strip (23 cells x 2x2 px)
    levels = gh.contribution_levels[-23:] if gh.contribution_levels else []
    if len(levels) < 23:
        levels = [0] * (23 - len(levels)) + levels
    hm_colors = ["#1b3130", "#29694f", "#45a177", "#7cd4a6", "#c8f7da"]
    for i, lv in enumerate(levels):
        col = hm_colors[max(0, min(4, int(lv)))]
        hx = sx + 2 + i * 3
        hy = sy + 27
        layer.rect(hx, hy, 2, 2, col)

    # ------------------------------------------------------------------
    # COFFEE CORNER (Espresso Machine, Coffee Mug, Articulated Brass Lamp)
    # ------------------------------------------------------------------
    layer.sprite(186, 73, COFFEE_MACHINE, COFFEE_MACHINE_PALETTE)
    layer.rect(209, 98, 10, 2, "#8c5c3e")
    layer.sprite(209, 89, COFFEE_MUG, MUG_PALETTE)

    # Articulated brass desk lamp
    layer.rect(219, 96, 7, 3, "#4d3221")
    layer.hline(220, 96, 5, "#d9a959")
    layer.line(223, 95, 224, 72, "#a3783b")
    layer.line(224, 72, 214, 62, "#d9a959")
    layer.rect(208, 61, 10, 2, "#d9a959")
    layer.rect(206, 63, 13, 3, "#3b7556")
    layer.hline(207, 63, 11, "#62a37a")
    layer.hline(206, 66, 13, "#264d39")
    layer.rect(209, 66, 6, 2, "#ffe596")
    layer.hline(210, 67, 4, "#ffffff")

    link_target = gh.latest_repo.url if gh.latest_repo else gh.profile_url
    link_title = (
        f"{gh.username} — Latest repo: {gh.latest_repo.name}"
        if gh.latest_repo
        else f"GitHub profile: {gh.username}"
    )
    hit_rect = f'<rect x="{sx}" y="{sy}" width="{sw}" height="{sh}" fill="transparent"/>'
    return wrap_link(link_target, link_title, hit_rect, css_class="monitor-link")


def _draw_horizontal_book(layer: PixelLayer, x: int, y: int, book: dict[str, Any]) -> None:
    """Draw a chunky horizontal collector's book with emblem icon, gold foil, and crisp title."""
    w = int(book.get("width", 52))
    h = 9
    spine = str(book["spine_color"])
    shade = str(book["shade_color"])
    hi = str(book["highlight_color"])
    accent = str(book["accent_color"])
    txt_col = str(book["text_color"])
    name = str(book["name"]).upper()
    icon_name = str(book.get("icon", "book"))

    layer.rect(x + 1, y + h, w, 1, "#1c100f")
    layer.rect(x, y, w, h, spine)
    layer.hline(x + 1, y + 1, w - 2, hi)
    layer.hline(x, y + h - 1, w, shade)
    layer.rect_outline(x, y, w, h, "#221414")
    layer.vline(x + 2, y + 1, h - 2, accent)
    layer.vline(x + w - 4, y + 1, h - 2, accent)
    layer.rect(x + w - 3, y + 1, 2, h - 2, "#f0e4cd")
    layer.px(x + w - 2, y + 3, "#cbbba0")
    layer.px(x + w - 2, y + 5, "#cbbba0")

    icon_rows = BOOK_ICONS.get(icon_name, BOOK_ICONS["book"])
    layer.sprite(x + 4, y + 2, icon_rows, {"#": accent})

    max_tw = w - 16
    label = truncate_to_width(name, max_tw, spacing=1, compact=True)
    layer.text(x + 11, y + 2, label, txt_col, spacing=1, compact=True, shadow=shade)


def _draw_bookshelf(config: dict[str, Any], gh: GitHubData, layer: PixelLayer, shade: PixelLayer) -> str:
    """Draw tall Japanese cedar bookshelf with decor, 5 featured books, and live GitHub repos."""
    bx, by, bw, bh = 233, 20, 69, 122
    shade.rect(bx + 1, by + 1, bw, bh, "#140b0c", alpha=0.45)
    layer.rect(bx, by, bw, bh, "#59382a")
    layer.rect_outline(bx, by, bw, bh, "#241512")
    layer.rect(bx - 1, by - 2, bw + 2, 4, "#6e4635")
    layer.hline(bx, by - 2, bw, "#94644b")
    layer.rect_outline(bx - 1, by - 2, bw + 2, 4, "#241512")

    ix, iw = bx + 3, bw - 6
    layer.rect(ix, by + 3, iw, bh - 8, "#291815")

    for sy in (43, 76, 102, 134):
        layer.rect(ix, sy, iw, 3, "#6b4432")
        layer.hline(ix, sy, iw, "#8f6048")
        layer.hline(ix, sy + 2, iw, "#382219")

    layer.rect(bx, by + bh - 5, bw, 5, "#472c21")
    layer.hline(bx, by + bh - 5, bw, "#6e4635")
    layer.rect_outline(bx, by + bh - 5, bw, 5, "#241512")

    # Top decorations perched above crown molding
    layer.sprite(236, 7, POTHOS_POT, PLANT_PALETTE)
    layer.sprite(232, 18, POTHOS_VINE, PLANT_PALETTE)
    # Framed Mt. Fuji postcard
    layer.rect(266, 8, 25, 11, "#6b4432")
    layer.rect_outline(266, 8, 25, 11, "#241512")
    layer.rect(268, 10, 21, 7, "#9dc1e0")
    layer.rect(268, 14, 21, 3, "#d98c72")
    layer.rect(274, 14, 9, 3, "#3c4b6e")
    layer.rect(276, 12, 5, 2, "#3c4b6e")
    layer.rect(277, 11, 3, 2, "#f7f3eb")
    layer.px(276, 13, "#f7f3eb")
    layer.px(280, 13, "#f7f3eb")

    # SHELF 1: Lucky Maneki-Neko + candle jar + cozy paperbacks
    layer.sprite(239, 32, MANEKI_NEKO, NEKO_PALETTE)
    layer.rect(255, 36, 7, 7, "#e8d8b7")
    layer.rect_outline(255, 36, 7, 7, "#4d3529")
    layer.rect(256, 37, 5, 3, "#f5c26e")
    layer.px(258, 35, "#241816")

    for mx, my, mw, mh, mcol, macc in (
        (267, 28, 5, 15, "#87404e", "#f5cb6e"),
        (273, 26, 6, 17, "#406b7d", "#d9f0f7"),
        (280, 29, 5, 14, "#6e7d47", "#f2e7d3"),
        (286, 27, 6, 16, "#a6633f", "#f7dfc4"),
        (293, 30, 4, 13, "#54477d", "#c9c2f2"),
    ):
        layer.rect(mx, my, mw, mh, mcol)
        layer.rect_outline(mx, my, mw, mh, "#221414")
        layer.hline(mx + 1, my + 2, mw - 2, macc)
        layer.hline(mx + 1, my + mh - 3, mw - 2, macc)

    # SHELF 2 & 3: The 5 FEATURED PROJECT BOOKS (data-driven from config/books.json!)
    books = config.get("books", [])
    book_links_svg: list[str] = []
    # Slots from bottom to top on Shelf 2 (3 books) and Shelf 3 (2 books)
    slots = [
        (238, 66),
        (239, 57),
        (242, 48),
        (240, 92),
        (243, 83),
    ]
    for b, (bx_pos, by_pos) in zip(books[:5], slots):
        name = str(b["name"])
        _draw_horizontal_book(layer, bx_pos, by_pos, b)
        bw_book = int(b.get("width", 52))
        resolved_url = gh.book_links.get(name)
        href = resolved_url if resolved_url else f"{gh.profile_url}?tab=repositories"
        title = (
            f"{name} — {resolved_url}"
            if resolved_url
            else f"{name} — Not yet public on {gh.username}"
        )
        hit = f'<rect x="{bx_pos}" y="{by_pos}" width="{bw_book}" height="9" fill="transparent"/>'
        book_links_svg.append(wrap_link(href, title, hit, css_class="book-link"))

    # Ribbon bookmark + ceramic teacup
    layer.vline(248, 57, 4, "#f06e6e")
    layer.rect(291, 95, 6, 7, "#e6d8be")
    layer.rect_outline(291, 95, 6, 7, "#594335")
    layer.hline(292, 97, 4, "#6a9177")

    # SHELF 4: Live actual GitHub repos from Shreyapaul29
    repo_colors = [
        ("#3d6e8f", "#a8dcf0"),
        ("#7d4460", "#f5c4d6"),
        ("#477559", "#c2f0cf"),
        ("#946233", "#fce0a6"),
        ("#5a4a8a", "#d6ccff"),
    ]
    rx = 239
    for idx, repo in enumerate(gh.repos[:5]):
        rw = 8
        rh = 24 - (idx % 2) * 3
        ry = 134 - rh
        col, acc = repo_colors[idx % len(repo_colors)]
        layer.rect(rx, ry, rw, rh, col)
        layer.rect_outline(rx, ry, rw, rh, "#221414")
        layer.hline(rx + 1, ry + 2, rw - 2, acc)
        layer.hline(rx + 1, ry + rh - 4, rw - 2, acc)
        layer.px(rx + rw // 2, ry + 5, "#ffd966")
        layer.vline(rx + 2, ry + 8, rh - 13, acc)
        if repo.url:
            hit = f'<rect x="{rx}" y="{ry}" width="{rw}" height="{rh}" fill="transparent"/>'
            tip = f"{repo.name} ({repo.language or 'Repo'}) — {repo.url}"
            book_links_svg.append(wrap_link(repo.url, tip, hit, css_class="book-link"))
        rx += rw + 2

    # Tiny leaning paperback + succulent bookend on right of shelf 4
    layer.rect(290, 128, 6, 6, "#b8644d")
    layer.rect_outline(290, 128, 6, 6, "#3b1f18")
    layer.rect(291, 124, 4, 4, "#67a36a")
    layer.px(292, 123, "#96d18a")
    layer.px(294, 125, "#427348")

    return "\n".join(book_links_svg)


def _draw_string_lights(layer: PixelLayer) -> tuple[str, str]:
    """Draw ceiling wire and return two staggered twinkling bulb SVG layers."""
    pts = [
        (16, 14), (42, 17), (70, 14), (102, 15), (140, 18),
        (180, 14), (218, 17), (255, 14), (298, 15),
    ]
    for i in range(len(pts) - 1):
        layer.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], "#261c1a")

    bulbs_a = PixelLayer(CANVAS_W, CANVAS_H, name="fairy-a", css_class="anim-twinkle-a")
    bulbs_b = PixelLayer(CANVAS_W, CANVAS_H, name="fairy-b", css_class="anim-twinkle-b")
    bulb_positions = [
        (26, 16), (48, 17), (66, 15), (88, 16), (118, 17),
        (144, 19), (168, 16), (198, 16), (222, 17), (248, 15), (278, 15),
    ]
    for i, (bx, by) in enumerate(bulb_positions):
        target = bulbs_a if i % 2 == 0 else bulbs_b
        target.circle_filled(bx, by, 2, "#ffb347", alpha=0.16)
        target.px(bx, by, "#fff0bd")
        target.px(bx, by + 1, "#ffca61")
    return bulbs_a.to_svg_group(), bulbs_b.to_svg_group()


def _draw_bottom_plate(layer: PixelLayer, weather: WeatherData, gh: GitHubData) -> None:
    """Clean micro status engraved along the bottom frame margin."""
    status = (
        "LIVE"
        if (weather.source in ("open-meteo", "openweathermap") or gh.source == "github-api")
        else "CACHE"
    )
    layer.text(10, 173, "THE DEVELOPER'S ROOM", "#9985a3", spacing=1, compact=True)
    right = f"{weather.city.upper()} {weather.local_time} IST * {status}"
    layer.text(CANVAS_W - 10, 173, right, "#c2a282", spacing=1, compact=True, align="right")


# ---------------------------------------------------------------------------
# ANIMATED CHARACTER & AMBIENT LAYERS
# ---------------------------------------------------------------------------

def _build_cat_svg() -> str:
    """Build multi-layered sleeping + breathing + twitching + stretching cat."""
    cx, cy = 52, 112

    sleep_base = PixelLayer(CANVAS_W, CANVAS_H, name="cat-sleep-base")
    sleep_base.sprite(cx, cy, CAT_SLEEP_BASE, CAT_PALETTE)

    breathe = PixelLayer(CANVAS_W, CANVAS_H, name="cat-breathe", css_class="anim-cat-breathe")
    breathe.sprite(cx, cy + 3, CAT_BREATHE_PATCH, CAT_PALETTE)

    ear = PixelLayer(CANVAS_W, CANVAS_H, name="cat-ear", css_class="anim-cat-ear")
    ear.sprite(cx, cy + 1, CAT_EAR_TWITCH, CAT_PALETTE)

    tail_a = PixelLayer(CANVAS_W, CANVAS_H, name="cat-tail-a", css_class="anim-cat-tail-a")
    tail_a.sprite(cx, cy + 7, CAT_TAIL_REST, CAT_PALETTE)

    tail_b = PixelLayer(CANVAS_W, CANVAS_H, name="cat-tail-b", css_class="anim-cat-tail-b")
    tail_b.sprite(cx, cy + 6, CAT_TAIL_UP, CAT_PALETTE)

    z1 = PixelLayer(CANVAS_W, CANVAS_H, name="cat-z1", css_class="anim-z1")
    z1.sprite(cx + 1, cy - 3, Z_SMALL, {"#": "#fff2d1"})
    z2 = PixelLayer(CANVAS_W, CANVAS_H, name="cat-z2", css_class="anim-z2")
    z2.sprite(cx + 5, cy - 9, Z_BIG, {"#": "#e6d5b8"})

    sleep_group = (
        '<g id="cat-sleeping" class="anim-cat-sleep-cycle">\n'
        + sleep_base.to_svg_group()
        + "\n"
        + breathe.to_svg_group()
        + "\n"
        + ear.to_svg_group()
        + "\n"
        + tail_a.to_svg_group()
        + "\n"
        + tail_b.to_svg_group()
        + "\n"
        + z1.to_svg_group()
        + "\n"
        + z2.to_svg_group()
        + "\n</g>"
    )

    stretch = PixelLayer(CANVAS_W, CANVAS_H, name="cat-stretch-pose", css_class="anim-cat-stretch-cycle")
    stretch.sprite(cx - 1, cy, CAT_STRETCH, CAT_PALETTE)
    stretch.px(cx + 2, cy - 2, "#ffe596")
    stretch.px(cx + 5, cy - 3, "#ffd479")

    return sleep_group + "\n" + stretch.to_svg_group()


def _build_ambient_svg() -> str:
    """Build steam, lamp glow flicker, candle flame, wind chime, blinking cursor, dust motes."""
    parts: list[str] = []

    steam_a = PixelLayer(CANVAS_W, CANVAS_H, name="steam-a", css_class="anim-steam-a")
    steam_a.sprite(209, 77, STEAM_FRAME_A, {"W": "#fff7eb", "w": "#d9cfc2"}, alpha=0.62)
    steam_b = PixelLayer(CANVAS_W, CANVAS_H, name="steam-b", css_class="anim-steam-b")
    steam_b.sprite(209, 77, STEAM_FRAME_B, {"W": "#fff7eb", "w": "#d9cfc2"}, alpha=0.58)
    parts.append(steam_a.to_svg_group())
    parts.append(steam_b.to_svg_group())

    lamp_glow = PixelLayer(CANVAS_W, CANVAS_H, name="lamp-glow", css_class="anim-lamp-flicker")
    for row in range(36):
        y_cur = 67 + row
        half_w = 5 + int(row * 0.52)
        fade = max(0.0, 0.14 * (1.0 - row / 42.0))
        if fade > 0.012:
            lamp_glow.hline(212 - half_w, y_cur, half_w * 2, "#ffc966", alpha=fade)
    parts.append(lamp_glow.to_svg_group())

    akari_glow = PixelLayer(CANVAS_W, CANVAS_H, name="akari-glow", css_class="anim-lantern-pulse")
    akari_glow.circle_filled(25, 152, 13, "#ffb957", alpha=0.09)
    akari_glow.circle_filled(25, 152, 8, "#ffd479", alpha=0.14)
    parts.append(akari_glow.to_svg_group())

    flame_halo = PixelLayer(CANVAS_W, CANVAS_H, name="candle-halo", css_class="anim-lantern-pulse")
    flame_halo.circle_filled(258, 34, 6, "#ffbd59", alpha=0.15)
    parts.append(flame_halo.to_svg_group())

    flame = PixelLayer(CANVAS_W, CANVAS_H, name="candle-flame", css_class="anim-candle")
    flame.px(258, 34, "#fff5ba")
    flame.px(258, 33, "#ffbe4f")
    parts.append(flame.to_svg_group())

    chime = PixelLayer(CANVAS_W, CANVAS_H, name="window-furin", css_class="anim-furin")
    chime.vline(34, 21, 3, "#8a6d56")
    chime.rect(32, 24, 5, 4, "#b8e3f5", alpha=0.85)
    chime.rect_outline(32, 24, 5, 4, "#5d8fa8")
    chime.px(33, 25, "#ffffff")
    chime.px(34, 28, "#f07c6e")
    chime.rect(33, 29, 3, 6, "#f5ead6")
    chime.px(34, 31, "#d95b52")
    chime.px(34, 33, "#d95b52")
    parts.append(chime.to_svg_group())

    cursor = PixelLayer(CANVAS_W, CANVAS_H, name="term-cursor", css_class="anim-cursor")
    cursor.rect(175, 63, 3, 5, "#9cf0be")
    parts.append(cursor.to_svg_group())

    led = PixelLayer(CANVAS_W, CANVAS_H, name="espresso-led", css_class="anim-led")
    led.px(195, 77, "#9cffc1")
    parts.append(led.to_svg_group())

    motes = PixelLayer(CANVAS_W, CANVAS_H, name="dust-motes", css_class="anim-motes")
    for mx, my in ((48, 78), (66, 91), (82, 102), (195, 72), (206, 81), (218, 75), (146, 56)):
        motes.px(mx, my, "#ffe8b0", 0.55)
    parts.append(motes.to_svg_group())

    return "\n".join(p for p in parts if p)


# ---------------------------------------------------------------------------
# SVG CSS ANIMATIONS (Zero JS, respects prefers-reduced-motion)
# ---------------------------------------------------------------------------

def _build_styles() -> str:
    return """
  svg { shape-rendering: crispEdges; }
  .book-link:hover rect { fill: #ffffff; opacity: 0.14; }
  .monitor-link:hover rect { fill: #9cf0be; opacity: 0.08; }

  @keyframes rainFallA {
    0%   { transform: translate(0px, 0px); }
    100% { transform: translate(-8px, 46px); }
  }
  @keyframes rainFallB {
    0%   { transform: translate(0px, 0px); }
    100% { transform: translate(-10px, 46px); }
  }
  @keyframes splashPulse {
    0%, 100% { opacity: 0.1; }
    45%      { opacity: 0.9; }
  }
  @keyframes snowFallA {
    0%   { transform: translate(0px, 0px); }
    50%  { transform: translate(3px, 23px); }
    100% { transform: translate(-1px, 46px); }
  }
  @keyframes snowFallB {
    0%   { transform: translate(0px, 0px); }
    50%  { transform: translate(-3px, 23px); }
    100% { transform: translate(2px, 46px); }
  }
  @keyframes cloudDriftSlow {
    0%, 100% { transform: translateX(0px); }
    50%      { transform: translateX(6px); }
  }
  @keyframes cloudDriftFast {
    0%, 100% { transform: translateX(0px); }
    50%      { transform: translateX(-8px); }
  }
  @keyframes fogDrift {
    0%, 100% { transform: translateX(-2px); opacity: 0.7; }
    50%      { transform: translateX(4px); opacity: 0.95; }
  }
  @keyframes twinkleA {
    0%, 100% { opacity: 1; }
    50%      { opacity: 0.35; }
  }
  @keyframes twinkleB {
    0%, 100% { opacity: 0.4; }
    50%      { opacity: 1; }
  }
  @keyframes shootingStar {
    0%, 84%  { opacity: 0; transform: translate(0px, 0px); }
    86%      { opacity: 0.95; transform: translate(0px, 0px); }
    92%      { opacity: 0.85; transform: translate(24px, 14px); }
    95%,100% { opacity: 0; transform: translate(34px, 20px); }
  }
  @keyframes lightningFlash {
    0%, 88%, 92%, 95%, 100% { opacity: 0; }
    89% { opacity: 0.65; }
    93% { opacity: 0.4; }
  }
  @keyframes catBreathe {
    0%, 100% { transform: translateY(0px); }
    50%      { transform: translateY(-1px); }
  }
  @keyframes catEarTwitch {
    0%, 88%, 96%, 100% { opacity: 0; }
    90%, 94%           { opacity: 1; }
  }
  @keyframes catTailA {
    0%, 62%, 100% { opacity: 1; }
    63%, 82%      { opacity: 0; }
  }
  @keyframes catTailB {
    0%, 62%, 100% { opacity: 0; }
    63%, 82%      { opacity: 1; }
  }
  @keyframes catSleepCycle {
    0%, 84%, 100% { opacity: 1; }
    85%, 97%      { opacity: 0; }
  }
  @keyframes catStretchCycle {
    0%, 84%, 100% { opacity: 0; }
    85%, 97%      { opacity: 1; }
  }
  @keyframes floatZ1 {
    0%   { opacity: 0; transform: translate(0px, 2px); }
    20%  { opacity: 0.9; }
    80%  { opacity: 0.5; transform: translate(2px, -5px); }
    100% { opacity: 0; transform: translate(3px, -7px); }
  }
  @keyframes floatZ2 {
    0%, 20% { opacity: 0; transform: translate(0px, 2px); }
    45%     { opacity: 0.8; }
    90%     { opacity: 0.35; transform: translate(3px, -5px); }
    100%    { opacity: 0; transform: translate(4px, -7px); }
  }
  @keyframes steamRiseA {
    0%   { opacity: 0.0; transform: translateY(2px); }
    35%  { opacity: 0.72; }
    100% { opacity: 0.0; transform: translateY(-4px); }
  }
  @keyframes steamRiseB {
    0%   { opacity: 0.6; transform: translateY(0px); }
    50%  { opacity: 0.1; transform: translateY(-3px); }
    51%  { opacity: 0.0; transform: translateY(3px); }
    100% { opacity: 0.6; transform: translateY(0px); }
  }
  @keyframes lampFlicker {
    0%, 100% { opacity: 0.95; }
    42%      { opacity: 0.82; }
    44%      { opacity: 1.0; }
    78%      { opacity: 0.88; }
  }
  @keyframes lanternPulse {
    0%, 100% { opacity: 0.85; }
    50%      { opacity: 1.0; }
  }
  @keyframes candleFlicker {
    0%, 100% { transform: translateY(0px); opacity: 1; }
    30%      { transform: translateY(-1px); opacity: 0.88; }
    65%      { transform: translateY(0px); opacity: 0.94; }
  }
  @keyframes furinSway {
    0%, 100% { transform: translateX(0px); }
    50%      { transform: translateX(1px); }
  }
  @keyframes cursorBlink {
    0%, 49%  { opacity: 1; }
    50%, 100% { opacity: 0; }
  }
  @keyframes moteFloat {
    0%, 100% { transform: translateY(0px); opacity: 0.35; }
    50%      { transform: translateY(-3px); opacity: 0.72; }
  }

  .anim-rain-a { animation: rainFallA 0.75s linear infinite; }
  .anim-rain-b { animation: rainFallB 0.55s linear infinite; }
  .anim-splash { animation: splashPulse 0.6s steps(2) infinite; }
  .anim-snow-a { animation: snowFallA 4.2s linear infinite; }
  .anim-snow-b { animation: snowFallB 5.6s linear infinite; }
  .anim-cloud-slow { animation: cloudDriftSlow 18s ease-in-out infinite; }
  .anim-cloud-fast { animation: cloudDriftFast 13s ease-in-out infinite; }
  .anim-fog { animation: fogDrift 11s ease-in-out infinite; }
  .anim-twinkle-a { animation: twinkleA 3.1s steps(2) infinite; }
  .anim-twinkle-b { animation: twinkleB 4.3s steps(2) infinite; }
  .anim-shooting-star { animation: shootingStar 15s linear infinite; }
  .anim-lightning { animation: lightningFlash 11s steps(1) infinite; }
  .anim-cat-breathe { animation: catBreathe 3.8s steps(2) infinite; }
  .anim-cat-ear { animation: catEarTwitch 6.5s steps(1) infinite; }
  .anim-cat-tail-a { animation: catTailA 7s steps(1) infinite; }
  .anim-cat-tail-b { animation: catTailB 7s steps(1) infinite; }
  .anim-cat-sleep-cycle { animation: catSleepCycle 18s steps(1) infinite; }
  .anim-cat-stretch-cycle { animation: catStretchCycle 18s steps(1) infinite; }
  .anim-z1 { animation: floatZ1 3.8s steps(6) infinite; }
  .anim-z2 { animation: floatZ2 3.8s steps(6) infinite; }
  .anim-steam-a { animation: steamRiseA 2.8s steps(5) infinite; }
  .anim-steam-b { animation: steamRiseB 2.8s steps(5) infinite; }
  .anim-lamp-flicker { animation: lampFlicker 4.6s ease-in-out infinite; }
  .anim-lantern-pulse { animation: lanternPulse 3.6s ease-in-out infinite; }
  .anim-candle { animation: candleFlicker 1.9s steps(3) infinite; }
  .anim-furin { animation: furinSway 3.4s steps(2) infinite; }
  .anim-cursor { animation: cursorBlink 1.1s steps(1) infinite; }
  .anim-led { animation: twinkleA 2.4s steps(2) infinite; }
  .anim-motes { animation: moteFloat 5.8s ease-in-out infinite; }

  @media (prefers-reduced-motion: reduce) {
    .anim-rain-a, .anim-rain-b, .anim-splash, .anim-snow-a, .anim-snow-b,
    .anim-cloud-slow, .anim-cloud-fast, .anim-fog, .anim-twinkle-a, .anim-twinkle-b,
    .anim-shooting-star, .anim-lightning, .anim-cat-breathe, .anim-cat-ear,
    .anim-cat-tail-a, .anim-cat-tail-b, .anim-cat-sleep-cycle, .anim-cat-stretch-cycle,
    .anim-z1, .anim-z2, .anim-steam-a, .anim-steam-b, .anim-lamp-flicker,
    .anim-lantern-pulse, .anim-candle, .anim-furin, .anim-cursor, .anim-led, .anim-motes {
      animation: none !important;
    }
    .anim-cat-stretch-cycle, .anim-cat-ear, .anim-cat-tail-b, .anim-lightning, .anim-shooting-star {
      opacity: 0 !important;
    }
  }
""".strip()


def generate_room_svg(
    config: dict[str, Any],
    weather: WeatherData,
    gh: GitHubData,
) -> str:
    """Assemble the complete animated pixel-art room SVG with proper alpha layering."""
    base = PixelLayer(CANVAS_W, CANVAS_H, name="room-base")
    wall_shade = PixelLayer(CANVAS_W, CANVAS_H, name="wall-shading")
    floor_shade = PixelLayer(CANVAS_W, CANVAS_H, name="floor-shading")

    _draw_room_shell(base, wall_shade, weather)
    _draw_window_frame(base, wall_shade, weather)

    window_scene_svg, window_beam_svg = build_window_weather_svg(weather)

    fg_window = PixelLayer(CANVAS_W, CANVAS_H, name="window-overlay")
    _draw_window_mullions_and_curtains(fg_window)

    furniture = PixelLayer(CANVAS_W, CANVAS_H, name="room-furniture")
    _draw_bed(furniture, floor_shade)
    _draw_notice_board(furniture, wall_shade, config, gh)
    monitor_link_svg = _draw_desk_and_computer(furniture, floor_shade, gh)
    book_links_svg = _draw_bookshelf(config, gh, furniture, floor_shade)
    fairy_a_svg, fairy_b_svg = _draw_string_lights(furniture)
    _draw_bottom_plate(furniture, weather, gh)

    cat_svg = _build_cat_svg()
    ambient_svg = _build_ambient_svg()

    desc = (
        f"Cozy pixel-art developer room for {escape(gh.username)} — "
        f"Live weather in {escape(weather.city)}: {weather.temperature_c:.1f}C {escape(weather.condition)}. "
        f"{gh.public_repos} public repos, {gh.total_contributions or 0} contributions."
    )
    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     xmlns:xlink="http://www.w3.org/1999/xlink"
     width="{CANVAS_W * SCALE}" height="{CANVAS_H * SCALE}"
     viewBox="0 0 {CANVAS_W} {CANVAS_H}"
     preserveAspectRatio="xMidYMid meet"
     shape-rendering="crispEdges"
     role="img"
     aria-label="The Developer's Room for {escape(gh.username)}">
  <title>The Developer's Room — {escape(gh.username)}</title>
  <desc>{desc}</desc>
  <defs>
    <clipPath id="window-clip">
      <rect x="24" y="21" width="70" height="46"/>
    </clipPath>
    <style type="text/css"><![CDATA[
{_build_styles()}
    ]]></style>
  </defs>
{base.to_svg_group()}
{wall_shade.to_svg_group()}
{window_scene_svg}
{fg_window.to_svg_group()}
{floor_shade.to_svg_group()}
{furniture.to_svg_group()}
{window_beam_svg}
{fairy_a_svg}
{fairy_b_svg}
{cat_svg}
{ambient_svg}
{monitor_link_svg}
{book_links_svg}
</svg>
"""
    return svg


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate The Developer's Room animated pixel-art SVG.")
    parser.add_argument("--config", type=Path, default=ROOT / "config" / "books.json")
    parser.add_argument("--output", type=Path, default=ROOT / "generated" / "room.svg")
    parser.add_argument("--cache-dir", type=Path, default=ROOT / "cache")
    parser.add_argument("--force-refresh", action="store_true", help="Bypass cache TTL and fetch fresh data.")
    parser.add_argument("--offline", action="store_true", help="Use cached/fallback data without network requests.")
    parser.add_argument(
        "--demo-weather",
        choices=["clear-night", "sunny", "rain", "cloudy", "thunderstorm", "fog"],
        default=None,
        help="Override weather state for preview/testing.",
    )
    args = parser.parse_args()

    config = load_config(args.config)
    loc = config["location"]
    username = config["github_username"]
    books = config["books"]

    weather = load_weather(
        cache_path=args.cache_dir / "weather.json",
        city=loc["name"],
        lat=loc["latitude"],
        lon=loc["longitude"],
        tz_name=loc["timezone"],
        force_refresh=args.force_refresh,
        offline=args.offline,
    )
    if args.demo_weather:
        demo_map = {
            "clear-night": ("clear", False, "CLEAR SKY", 21.4, "21:30"),
            "sunny": ("clear", True, "SUNNY", 28.5, "13:15"),
            "rain": ("rain", False, "LIGHT RAIN", 22.8, "20:45"),
            "cloudy": ("cloudy", True, "OVERCAST", 24.2, "16:20"),
            "thunderstorm": ("thunderstorm", False, "STORM", 23.1, "22:10"),
            "fog": ("fog", False, "MISTY FOG", 16.5, "05:40"),
        }
        cat, is_day, label, temp, ltime = demo_map[args.demo_weather]
        weather = WeatherData.from_dict(
            {
                **weather.to_dict(),
                "category": cat,
                "is_day": is_day,
                "condition": label,
                "temperature_c": temp,
                "local_time": ltime,
                "source": "demo",
            }
        )

    gh = load_github_data(
        cache_path=args.cache_dir / "github.json",
        username=username,
        books_config=books,
        force_refresh=args.force_refresh,
        offline=args.offline,
    )

    svg = generate_room_svg(config, weather, gh)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(svg, encoding="utf-8")

    resolved = sum(1 for v in gh.book_links.values() if v)
    print(
        f"Generated {args.output} ({len(svg):,} bytes) | "
        f"Weather: {weather.city} {weather.temperature_c:.1f}C {weather.condition} ({weather.source}) | "
        f"GitHub: {gh.username} repos={gh.public_repos} contrib={gh.total_contributions} ({gh.source}) | "
        f"Books resolved: {resolved}/{len(books)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
