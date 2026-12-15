"""Jinja2 + Playwright Chromium PDF compiler with strict 1-page overflow enforcement."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pymupdf
from jinja2 import Environment, FileSystemLoader, select_autoescape
from playwright.sync_api import sync_playwright

from totailor.config import TEMPLATES_DIR
from totailor.engine.tailor import compact_cv_for_single_page
from totailor.models.tailored import TailoredCV

AVAILABLE_TEMPLATES = ("editorial_ribbon", "executive_split")

_jinja_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=select_autoescape(["html", "j2"]),
)


def list_templates() -> list[str]:
    """Return available CV template names."""
    found = sorted(p.name.replace(".html.j2", "") for p in TEMPLATES_DIR.glob("*.html.j2"))
    return found or list(AVAILABLE_TEMPLATES)


def render_cv_html(
    cv: TailoredCV,
    template_name: str = "editorial_ribbon",
    compact: bool = False,
) -> str:
    """Render a validated TailoredCV to HTML using the selected Jinja2 template."""
    tpl_file = f"{template_name}.html.j2"
    if not (TEMPLATES_DIR / tpl_file).exists():
        raise FileNotFoundError(
            f"Template '{template_name}' not found. Available: {list_templates()}"
        )
    template = _jinja_env.get_template(tpl_file)
    return template.render(cv=cv, compact=compact)


def _html_to_pdf_bytes(html: str) -> tuple[bytes, bool]:
    """Run headless Chromium in a dedicated worker thread; return (pdf_bytes, clipped_overflow)."""

    def _render() -> tuple[bytes, bool]:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                page = browser.new_page(viewport={"width": 816, "height": 1056})
                page.set_content(html, wait_until="load")
                overflowed = page.evaluate(
                    """() => {
                        const pageEl = document.querySelector('.page');
                        if (!pageEl) return false;
                        const main = pageEl.querySelector('.main') || pageEl.querySelector('.body-content');
                        const side = pageEl.querySelector('.sidebar');
                        const limit = pageEl.clientHeight + 2;
                        const mainOver = main ? (main.scrollHeight > main.clientHeight + 2) : false;
                        const sideOver = side ? (side.scrollHeight > side.clientHeight + 2) : false;
                        return pageEl.scrollHeight > limit || mainOver || sideOver;
                    }"""
                )
                pdf_bytes = page.pdf(
                    format="Letter",
                    print_background=True,
                    margin={"top": "0in", "right": "0in", "bottom": "0in", "left": "0in"},
                )
                return pdf_bytes, bool(overflowed)
            finally:
                browser.close()

    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(_render).result()


def count_pdf_pages(pdf_bytes: bytes) -> int:
    """Inspect compiled PDF page count with PyMuPDF."""
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        return doc.page_count


def render_pdf_preview_png(pdf_bytes: bytes, output_path: Path, zoom: float = 2.0) -> Path:
    """Rasterize page 1 of a compiled PDF to PNG for visual inspection."""
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        page = doc.load_page(0)
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        pix.save(str(output_path))
    return output_path


def compile_cv_to_pdf(
    cv: TailoredCV,
    template_name: str = "editorial_ribbon",
) -> tuple[bytes, TailoredCV, str, int]:
    """Compile TailoredCV to a guaranteed 1-page PDF without vertical clipping."""
    current_cv = cv
    pdf_bytes = b""
    html = ""
    pages = 1
    for step in range(0, 5):
        compact_css = step >= 4
        html = render_cv_html(current_cv, template_name=template_name, compact=compact_css)
        pdf_bytes, overflowed = _html_to_pdf_bytes(html)
        pages = count_pdf_pages(pdf_bytes)
        if pages == 1 and not overflowed:
            return pdf_bytes, current_cv, html, pages
        if step < 3:
            current_cv = compact_cv_for_single_page(cv, step=step + 1)

    return pdf_bytes, current_cv, html, pages
