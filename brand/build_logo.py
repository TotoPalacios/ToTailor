"""Generate the ToTailor logo suite (SVG + PNG) from precise geometry.

Run:  python brand/build_logo.py
Needs: fonttools (installed with the project deps) and brand/_work/Inter-ExtraBold.ttf (OFL).
"""

from __future__ import annotations

from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
FONT = HERE / "_work" / "Inter-ExtraBold.ttf"

RED, CRIMSON, BLACK, WHITE, STONE = "#E31B23", "#7C0808", "#111111", "#FFFFFF", "#BFBFA8"


# --------------------------------------------------------------------------
# MARK  (96 x 96 grid)
# A modular "T": the crossbar is three discrete blocks (the master profile's
# modules); the stem is sliced on a diagonal and its lower half is realigned
# in red (the tailored cut). Deep crimson gives the layered depth used in the
# resume templates. A folded page corner nods to the 1-page output.
# --------------------------------------------------------------------------
def mark_body(hairline: bool = False) -> str:
    edge = (
        f'<rect x="0.5" y="0.5" width="95" height="95" rx="11.5" fill="none" '
        f'stroke="{STONE}" stroke-opacity="0.35"/>'
        if hairline
        else ""
    )
    return f"""
  <rect width="96" height="96" fill="{BLACK}"/>
  <!-- folded page corner (the 1-page promise) -->
  <polygon points="80,0 96,0 96,16" fill="{CRIMSON}"/>
  <polygon points="80,0 96,16 80,16" fill="{RED}"/>
  <!-- modular crossbar: three equal source modules -->
  <rect x="14" y="26" width="20" height="14" fill="{WHITE}"/>
  <rect x="38" y="26" width="20" height="14" fill="{WHITE}"/>
  <rect x="62" y="26" width="20" height="14" fill="{WHITE}"/>
  <!-- stem, upper: the untouched source -->
  <polygon points="39,44 57,44 57,58 39,66" fill="{WHITE}"/>
  <!-- the tailored cut: crimson side-face depth + realigned red lower stem -->
  <polygon points="57,62 65,58 65,78 57,82" fill="{CRIMSON}"/>
  <polygon points="39,70 57,62 57,82 39,82" fill="{RED}"/>
  {edge}
"""


def mark_svg(size: int = 512, rounded: bool = True) -> str:
    clip = (
        '<clipPath id="r"><rect width="96" height="96" rx="12"/></clipPath><g clip-path="url(#r)">'
        if rounded
        else "<g>"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96" width="{size}" height="{size}" '
        f'role="img" aria-label="ToTailor"><title>ToTailor</title>{clip}{mark_body()}</g></svg>'
    )


# --------------------------------------------------------------------------
# WORDMARK (outlined from Inter ExtraBold, tracked wide, TO in red)
# --------------------------------------------------------------------------
def wordmark_paths(text: str, size: float, tracking: float, colors: dict[int, str]):
    font = TTFont(str(FONT))
    gs = font.getGlyphSet()
    cmap = font.getBestCmap()
    upm = font["head"].unitsPerEm
    cap = font["OS/2"].sCapHeight
    scale = size / upm
    x = 0.0
    out = []
    for i, ch in enumerate(text):
        name = cmap[ord(ch)]
        pen = SVGPathPen(gs)
        gs[name].draw(pen)
        d = pen.getCommands()
        out.append(
            f'<path transform="translate({x:.2f} {cap * scale:.2f}) scale({scale:.5f} {-scale:.5f})" '
            f'd="{d}" fill="{colors[i]}"/>'
        )
        x += gs[name].width * scale + tracking
    width = x - tracking
    return "\n  ".join(out), width, cap * scale


def lockup_svg(theme: str = "light") -> str:
    ink = BLACK if theme == "light" else WHITE
    word, w, h = wordmark_paths(
        "TOTAILOR",
        size=44,
        tracking=6,
        colors={0: RED, 1: RED, **{i: ink for i in range(2, 8)}},
    )
    mark, gap = 64, 20
    total_w = mark + gap + w
    ty = (mark - h) / 2
    hair = theme == "dark"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w:.1f} {mark}" '
        f'width="{total_w * 4:.0f}" height="{mark * 4}" role="img" aria-label="ToTailor">'
        f"<title>ToTailor</title>"
        f'<g transform="scale({mark / 96:.5f})">'
        f'<clipPath id="r"><rect width="96" height="96" rx="12"/></clipPath>'
        f'<g clip-path="url(#r)">{mark_body(hair)}</g></g>'
        f'<g transform="translate({mark + gap} {ty:.2f})">\n  {word}\n</g></svg>'
    )


def stacked_svg(theme: str = "light") -> str:
    ink = BLACK if theme == "light" else WHITE
    word, w, h = wordmark_paths(
        "TOTAILOR",
        size=40,
        tracking=8,
        colors={0: RED, 1: RED, **{i: ink for i in range(2, 8)}},
    )
    mark, gap = 120, 26
    total_w = max(w, mark)
    total_h = mark + gap + h
    hair = theme == "dark"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w:.1f} {total_h:.1f}" '
        f'width="{total_w * 3:.0f}" height="{total_h * 3:.0f}" role="img" aria-label="ToTailor">'
        f"<title>ToTailor</title>"
        f'<g transform="translate({(total_w - mark) / 2:.1f} 0) scale({mark / 96:.5f})">'
        f'<clipPath id="r"><rect width="96" height="96" rx="12"/></clipPath>'
        f'<g clip-path="url(#r)">{mark_body(hair)}</g></g>'
        f'<g transform="translate({(total_w - w) / 2:.1f} {mark + gap})">\n  {word}\n</g></svg>'
    )


def favicon_svg() -> str:
    return mark_svg(64, rounded=True)


def sheet_html(files: dict[str, str]) -> str:
    def card(bg: str, svg: str, label: str, fg: str) -> str:
        return (
            f'<div class="card" style="background:{bg};color:{fg}"><div class="art">{svg}</div>'
            f"<span>{label}</span></div>"
        )

    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;padding:48px;background:#f3f2ec;font-family:Inter,'Segoe UI',sans-serif;width:1500px}}
h1{{font-size:13px;letter-spacing:.2em;text-transform:uppercase;color:#2B2B1F;margin:0 0 22px}}
.grid{{display:grid;grid-template-columns:1.25fr 1.25fr .8fr;gap:18px}}
.card{{border-radius:12px;padding:34px;display:flex;flex-direction:column;justify-content:space-between;
  min-height:250px;border:1px solid rgba(43,43,31,.14)}}
.card span{{font-size:11px;letter-spacing:.14em;text-transform:uppercase;opacity:.65;margin-top:22px}}
.art{{display:flex;align-items:center;justify-content:center;flex:1}}
.art svg{{max-width:100%;height:auto}}
.sizes{{display:flex;gap:22px;align-items:flex-end}}
</style></head><body><h1>ToTailor — Logo System</h1>
<div class="grid">
{card("#FFFFFF", files["lockup_light"], "Primary lockup · light", "#111")}
{card("#111111", files["lockup_dark"], "Primary lockup · dark", "#fff")}
{card("#E31B23", files["mark_big"], "Mark · on brand red", "#fff")}
{card("#FFFFFF", files["stacked_light"], "Stacked", "#111")}
{card("#111111", files["stacked_dark"], "Stacked · dark", "#fff")}
<div class="card" style="background:#fff;color:#111"><div class="art sizes">{files["s96"]}{files["s48"]}{files["s32"]}{files["s16"]}</div><span>Mark scale test · 96 / 48 / 32 / 16</span></div>
</div></body></html>"""


def main() -> None:
    files = {
        "logo-mark.svg": mark_svg(),
        "logo-mark-square.svg": mark_svg(rounded=False),
        "logo-lockup-light.svg": lockup_svg("light"),
        "logo-lockup-dark.svg": lockup_svg("dark"),
        "logo-stacked-light.svg": stacked_svg("light"),
        "logo-stacked-dark.svg": stacked_svg("dark"),
        "favicon.svg": favicon_svg(),
    }
    for name, svg in files.items():
        (HERE / name).write_text(svg, encoding="utf-8")

    def px(n: int) -> str:
        return mark_svg(n)

    (HERE / "_work" / "sheet.html").write_text(
        sheet_html(
            {
                "lockup_light": files["logo-lockup-light.svg"],
                "lockup_dark": files["logo-lockup-dark.svg"],
                "stacked_light": files["logo-stacked-light.svg"],
                "stacked_dark": files["logo-stacked-dark.svg"],
                "mark_big": mark_svg(150),
                "s96": px(96),
                "s48": px(48),
                "s32": px(32),
                "s16": px(16),
            }
        ),
        encoding="utf-8",
    )
    print("wrote", ", ".join(files))


if __name__ == "__main__":
    main()
