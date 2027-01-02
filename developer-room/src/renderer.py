"""Integer-grid pixel-art SVG renderer with horizontal run-length encoding."""

from __future__ import annotations

from html import escape
from typing import Iterable

from assets.fonts.pixel_font import get_glyph, measure_text


class PixelLayer:
    """Sparse integer pixel buffer that compiles into crisp RLE SVG <rect> elements."""

    def __init__(self, width: int, height: int, name: str = "", css_class: str = ""):
        self.width = width
        self.height = height
        self.name = name
        self.css_class = css_class
        # Maps (x, y) -> (hex_color, opacity)
        self._pixels: dict[tuple[int, int], tuple[str, float]] = {}

    def px(self, x: int, y: int, color: str | None, alpha: float = 1.0) -> None:
        if color is None or alpha <= 0:
            return
        ix, iy = int(x), int(y)
        if 0 <= ix < self.width and 0 <= iy < self.height:
            self._pixels[(ix, iy)] = (color, round(alpha, 3))

    def erase(self, x: int, y: int) -> None:
        self._pixels.pop((int(x), int(y)), None)

    def rect(self, x: int, y: int, w: int, h: int, color: str | None, alpha: float = 1.0) -> None:
        if color is None or w <= 0 or h <= 0 or alpha <= 0:
            return
        x0 = max(0, int(x))
        y0 = max(0, int(y))
        x1 = min(self.width, int(x + w))
        y1 = min(self.height, int(y + h))
        val = (color, round(alpha, 3))
        for yy in range(y0, y1):
            for xx in range(x0, x1):
                self._pixels[(xx, yy)] = val

    def rect_outline(self, x: int, y: int, w: int, h: int, color: str, alpha: float = 1.0) -> None:
        self.rect(x, y, w, 1, color, alpha)
        self.rect(x, y + h - 1, w, 1, color, alpha)
        self.rect(x, y, 1, h, color, alpha)
        self.rect(x + w - 1, y, 1, h, color, alpha)

    def dither_rect(
        self,
        x: int,
        y: int,
        w: int,
        h: int,
        c1: str,
        c2: str,
        pattern: str = "checker",
        alpha: float = 1.0,
    ) -> None:
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)):
                if pattern == "checker":
                    col = c1 if (xx + yy) % 2 == 0 else c2
                elif pattern == "sparse":
                    col = c2 if ((xx + yy * 2) % 4 == 0) else c1
                elif pattern == "vstripe":
                    col = c1 if xx % 2 == 0 else c2
                elif pattern == "hstripe":
                    col = c1 if yy % 2 == 0 else c2
                else:
                    col = c1
                self.px(xx, yy, col, alpha)

    def hline(self, x: int, y: int, length: int, color: str, alpha: float = 1.0) -> None:
        self.rect(x, y, length, 1, color, alpha)

    def vline(self, x: int, y: int, length: int, color: str, alpha: float = 1.0) -> None:
        self.rect(x, y, 1, length, color, alpha)

    def line(self, x0: int, y0: int, x1: int, y1: int, color: str, alpha: float = 1.0) -> None:
        """Bresenham integer pixel line."""
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.px(x0, y0, color, alpha)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle_filled(self, cx: int, cy: int, r: int, color: str, alpha: float = 1.0) -> None:
        r2 = r * r
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= r2:
                    self.px(cx + dx, cy + dy, color, alpha)

    def sprite(
        self,
        x: int,
        y: int,
        rows: Iterable[str],
        palette: dict[str, str | None],
        flip_x: bool = False,
        alpha: float = 1.0,
    ) -> None:
        for dy, row in enumerate(rows):
            seq = row[::-1] if flip_x else row
            for dx, ch in enumerate(seq):
                if ch in (".", " "):
                    continue
                col = palette.get(ch)
                if col:
                    self.px(x + dx, y + dy, col, alpha)

    def text(
        self,
        x: int,
        y: int,
        text: str,
        color: str,
        spacing: int = 1,
        compact: bool = False,
        shadow: str | None = None,
        align: str = "left",
        alpha: float = 1.0,
    ) -> int:
        tw = measure_text(text, spacing=spacing, compact=compact)
        if align == "center":
            start_x = int(x - tw // 2)
        elif align == "right":
            start_x = int(x - tw)
        else:
            start_x = int(x)

        cx = start_x
        for ch in text:
            glyph = get_glyph(ch, compact=compact)
            gw = len(glyph[0])
            for dy, row in enumerate(glyph):
                for dx, bit in enumerate(row):
                    if bit == "#":
                        if shadow:
                            self.px(cx + dx, y + dy + 1, shadow, alpha)
                        self.px(cx + dx, y + dy, color, alpha)
            cx += gw + spacing
        return tw

    def to_svg_rects(self) -> list[str]:
        """Encode pixels as 2D-merged integer rectangles grouped into compact SVG <path>s."""
        if not self._pixels:
            return []

        rows: dict[int, list[tuple[int, tuple[str, float]]]] = {}
        for (x, y), style in self._pixels.items():
            rows.setdefault(y, []).append((x, style))

        # Step 1: horizontal run-length encode each row
        hruns_by_style_and_y: dict[tuple[str, float], dict[int, list[tuple[int, int]]]] = {}
        for y in sorted(rows):
            row_items = sorted(rows[y], key=lambda item: item[0])
            if not row_items:
                continue
            run_x, run_style = row_items[0]
            run_len = 1
            for x, style in row_items[1:]:
                if x == run_x + run_len and style == run_style:
                    run_len += 1
                else:
                    hruns_by_style_and_y.setdefault(run_style, {}).setdefault(y, []).append((run_x, run_len))
                    run_x, run_style, run_len = x, style, 1
            hruns_by_style_and_y.setdefault(run_style, {}).setdefault(y, []).append((run_x, run_len))

        # Step 2: vertically merge identical (x, width) runs across consecutive rows
        out: list[str] = []
        for (color, alpha), by_y in hruns_by_style_and_y.items():
            active: dict[tuple[int, int], tuple[int, int]] = {}  # (x, w) -> (start_y, height)
            rects: list[tuple[int, int, int, int]] = []
            prev_y: int | None = None
            for y in sorted(by_y):
                if prev_y is not None and y != prev_y + 1:
                    for (rx, rw), (sy, rh) in active.items():
                        rects.append((rx, sy, rw, rh))
                    active.clear()
                cur_spans = set(by_y[y])
                # Flush spans that did not continue
                for span in list(active):
                    if span not in cur_spans:
                        sy, rh = active.pop(span)
                        rects.append((span[0], sy, span[1], rh))
                for span in cur_spans:
                    if span in active:
                        sy, rh = active[span]
                        active[span] = (sy, rh + 1)
                    else:
                        active[span] = (y, 1)
                prev_y = y
            for (rx, rw), (sy, rh) in active.items():
                rects.append((rx, sy, rw, rh))

            alpha_attr = f' opacity="{alpha:g}"' if alpha < 1.0 else ""
            d_parts = [f"M{rx} {ry}h{rw}v{rh}h-{rw}z" for rx, ry, rw, rh in rects]
            out.append(f'<path fill="{escape(color)}"{alpha_attr} d="{"".join(d_parts)}"/>')
        return out

    def to_svg_group(self, extra_attrs: str = "") -> str:
        content = self.to_svg_rects()
        if not content:
            return ""
        attrs = []
        if self.name:
            attrs.append(f'id="{escape(self.name)}"')
        if self.css_class:
            attrs.append(f'class="{escape(self.css_class)}"')
        if extra_attrs:
            attrs.append(extra_attrs.strip())
        attr_str = (" " + " ".join(attrs)) if attrs else ""
        return f"<g{attr_str}>\n" + "\n".join(content) + "\n</g>"


def wrap_link(href: str, title: str, inner_svg: str, css_class: str = "book-link") -> str:
    """Wrap SVG elements in a clean accessible hyperlink."""
    safe_href = escape(href, quote=True)
    safe_title = escape(title)
    cls_attr = f' class="{escape(css_class)}"' if css_class else ""
    return (
        f'<a href="{safe_href}" xlink:href="{safe_href}" target="_blank" '
        f'rel="noopener noreferrer"{cls_attr}>'
        f"<title>{safe_title}</title>"
        f"{inner_svg}</a>"
    )
