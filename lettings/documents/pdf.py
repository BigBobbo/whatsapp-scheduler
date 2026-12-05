"""Render HTML templates to PDF with xhtml2pdf.

The renderer may not fetch anything over the network and may only read the font directory, so
nothing in a template (or in escaped user content) can make it reach other files or hosts. A
Unicode TrueType font is embedded when one is available, so names such as "Łukasz" or "Oisín"
print correctly; ReportLab's bundled Vera font is the fallback.
"""

import logging
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from django.conf import settings
from django.template.loader import render_to_string

logger = logging.getLogger(__name__)

FONT_CANDIDATES = [
    # (regular, bold)
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    ("/usr/share/fonts/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"),
    ("/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"),
    (
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ),
]


class PdfError(Exception):
    pass


@lru_cache(maxsize=1)
def pdf_fonts() -> tuple[Path, Path] | None:
    """(regular, bold) TrueType fonts to embed. ``DOCUMENTS_PDF_FONTS`` in settings overrides."""
    candidates = list(FONT_CANDIDATES)
    configured = getattr(settings, "DOCUMENTS_PDF_FONTS", None)
    if configured:
        candidates.insert(0, tuple(configured))
    try:
        import reportlab

        bundled = Path(reportlab.__file__).parent / "fonts"
        candidates.append((str(bundled / "Vera.ttf"), str(bundled / "VeraBd.ttf")))
    except ImportError:  # pragma: no cover - reportlab is a dependency of xhtml2pdf
        pass
    for regular, bold in candidates:
        regular, bold = Path(regular), Path(bold)
        if regular.is_file():
            return regular, (bold if bold.is_file() else regular)
    return None


def html_to_pdf(html: str) -> bytes:
    from xhtml2pdf import pisa
    from xhtml2pdf.config.resources import ResourceAccessPolicy

    fonts = pdf_fonts()
    roots = tuple({font.parent.resolve() for font in fonts}) if fonts else ()
    policy = ResourceAccessPolicy.server(base_dir=None, allow_remote=False, extra_roots=roots)
    out = BytesIO()
    result = pisa.CreatePDF(src=html, dest=out, encoding="utf-8", resource_policy=policy)
    if result.err:
        raise PdfError(f"Could not create the PDF ({result.err} errors).")
    return out.getvalue()


def render_pdf(template_name: str, context: dict) -> bytes:
    fonts = pdf_fonts()
    context = {
        **context,
        "pdf_font_regular": fonts[0].as_posix() if fonts else "",
        "pdf_font_bold": fonts[1].as_posix() if fonts else "",
    }
    return html_to_pdf(render_to_string(template_name, context))
