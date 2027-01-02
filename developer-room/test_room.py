"""Lightweight validation suite for The Developer's Room SVG and data pipelines."""

from __future__ import annotations

import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.room_generator import generate_room_svg, load_config
from src.weather import WeatherData


def validate_svg_xml(svg_text: str) -> ET.Element:
    root = ET.fromstring(svg_text)
    assert root.tag.endswith("svg"), f"Unexpected root tag: {root.tag}"
    assert root.attrib.get("viewBox") == "0 0 320 180", "viewBox must preserve 320x180 pixel grid"
    assert root.attrib.get("preserveAspectRatio") == "xMidYMid meet"
    assert root.attrib.get("shape-rendering") == "crispEdges"
    assert "<script" not in svg_text.lower(), "SVG must not contain JavaScript for GitHub README safety"
    assert "prefers-reduced-motion" in svg_text, "SVG must respect reduced-motion preferences"
    return root


def main() -> int:
    svg_path = ROOT / "generated" / "room.svg"
    assert svg_path.exists(), f"Missing generated SVG: {svg_path}"
    svg_text = svg_path.read_text(encoding="utf-8")
    root = validate_svg_xml(svg_text)

    # Confirm key semantic groups exist
    ids = {el.attrib.get("id") for el in root.iter() if el.attrib.get("id")}
    required_ids = {
        "room-base",
        "window-sky",
        "window-hills",
        "room-furniture",
        "cat-sleeping",
        "cat-stretch-pose",
        "steam-a",
        "lamp-glow",
        "term-cursor",
    }
    missing = required_ids - ids
    assert not missing, f"Missing expected SVG layers: {sorted(missing)}"

    # Confirm all resolved book URLs are valid HTTPS links
    gh_cache = json.loads((ROOT / "cache" / "github.json").read_text(encoding="utf-8"))
    for book_name, url in gh_cache.get("book_links", {}).items():
        if url is not None:
            assert url.startswith("https://"), f"Unexpected URL for {book_name}: {url}"

    # Verify all weather categories produce valid XML
    config = load_config(ROOT / "config" / "books.json")
    from src.github_data import GitHubData

    gh = GitHubData.from_dict(gh_cache)
    for cat, is_day, label in (
        ("clear", True, "SUNNY"),
        ("clear", False, "CLEAR SKY"),
        ("partly_cloudy", True, "PT CLOUDY"),
        ("cloudy", False, "OVERCAST"),
        ("rain", False, "LIGHT RAIN"),
        ("thunderstorm", False, "STORM"),
        ("fog", False, "MISTY FOG"),
        ("snow", False, "SNOWFALL"),
    ):
        w = WeatherData(
            city="Guwahati",
            temperature_c=23.5,
            apparent_c=24.0,
            humidity=70,
            wind_kmh=6.0,
            cloud_cover=30,
            precipitation_mm=0.0,
            weather_code=0,
            condition=label,
            category=cat,
            is_day=is_day,
            local_time="20:30",
            local_date="2027-01-02",
            fetched_at=0.0,
            source="test",
        )
        out = generate_room_svg(config, w, gh)
        validate_svg_xml(out)

    # Ensure no tokens/secrets are accidentally embedded in generated SVG or cache
    forbidden = ("ghp_", "github_pat_", "OPENWEATHER_API_KEY")
    for text_path in (svg_path, ROOT / "cache" / "github.json", ROOT / "cache" / "weather.json"):
        txt = text_path.read_text(encoding="utf-8")
        for token_marker in forbidden:
            assert token_marker not in txt, f"Secret marker {token_marker} found in {text_path}"

    print(
        f"PASS: {svg_path.name} ({len(svg_text):,} bytes), "
        f"{len(ids)} layers, 8 weather scenes validated, zero JS, zero secrets."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
