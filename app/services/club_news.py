import re
import time

import httpx

from app.config import (
    CLUB_NEWS_CACHE_SECONDS,
    CLUB_NEWS_EMBED_SCALE,
    CLUB_NEWS_SITE_WIDTH,
    CLUB_NEWS_URL,
)

_cache: dict = {
    "html": "",
    "fetched_at": 0.0,
    "version": 6,
    "site_width": CLUB_NEWS_SITE_WIDTH,
    "embed_scale": CLUB_NEWS_EMBED_SCALE,
}

_BASE_TAG = f'<base href="{CLUB_NEWS_URL}">'

_SITE_WIDTH_PATTERNS = (
    r'"siteWidth"\s*:\s*(\d+)',
    r'"wixSiteWidth"\s*:\s*(\d+)',
    r'data-site-width="(\d+)"',
    r"--wix-site-width:\s*(\d+)px",
    r'id="site-root"[^>]*\bwidth:\s*(\d+)px',
)


def detect_site_width(html: str, fallback: int = CLUB_NEWS_SITE_WIDTH) -> int:
    for pattern in _SITE_WIDTH_PATTERNS:
        match = re.search(pattern, html, re.IGNORECASE)
        if not match:
            continue
        width = int(match.group(1))
        if 320 <= width <= 2400:
            return width
    return fallback


def _kiosk_style(site_width: int, embed_scale: float) -> str:
    scale = embed_scale if 0 < embed_scale <= 2 else 1.0
    return f"""
<style id="platzbuchung-kiosk">
  /*
    Skalierung passiert hier (Extraktion), nicht am iframe.
    data-platzbuchung-layout-width = Layout-Breite vor Zoom
    data-platzbuchung-embed-scale = eingebetteter Zoom-Faktor
  */
  html {{
    margin: 0 !important;
    padding: 0 !important;
    width: {site_width}px !important;
    min-width: {site_width}px !important;
    max-width: {site_width}px !important;
    overflow-x: hidden !important;
    background: #fff !important;
    zoom: {scale};
  }}
  body {{
    margin: 0 !important;
    padding: 0 !important;
    width: {site_width}px !important;
    min-width: {site_width}px !important;
    max-width: {site_width}px !important;
    min-height: 0 !important;
    height: auto !important;
    overflow-x: hidden !important;
    overflow-y: hidden !important;
    background: #fff !important;
  }}
  #site-root, #masterPage, #SITE_PAGES, #PAGES_CONTAINER, .site-root {{
    min-height: 0 !important;
    height: auto !important;
    width: {site_width}px !important;
    min-width: {site_width}px !important;
    max-width: {site_width}px !important;
    margin-left: 0 !important;
    margin-right: 0 !important;
    padding-left: 0 !important;
    padding-right: 0 !important;
    overflow-x: hidden !important;
    left: 0 !important;
    transform: none !important;
  }}
  a, button, [role="button"], input, select, textarea, label,
  [data-testid="linkElement"], .wixui-button {{
    pointer-events: none !important;
    cursor: default !important;
  }}
  #SITE_HEADER, #SITE_FOOTER, #SCROLL_TO_TOP,
  [data-testid="mesh-container-header"], [data-testid="mesh-container-footer"] {{
    display: none !important;
  }}
</style>
<script id="platzbuchung-layout-meta">
  document.documentElement.dataset.platzbuchungLayoutWidth = "{site_width}";
  document.documentElement.dataset.platzbuchungEmbedScale = "{scale}";
</script>
<script id="platzbuchung-measure">
(function () {{
  function visible(el) {{
    const s = getComputedStyle(el);
    if (s.display === "none" || s.visibility === "hidden" || Number(s.opacity) === 0) {{
      return false;
    }}
    const r = el.getBoundingClientRect();
    return r.width > 2 && r.height > 2;
  }}

  function measure() {{
    const scrollY = window.scrollY || document.documentElement.scrollTop || 0;
    const roots = ["SITE_PAGES", "PAGES_CONTAINER", "site-root", "masterPage"]
      .map((id) => document.getElementById(id))
      .filter(Boolean);
    const scanRoot = roots[0] || document.body;
    let maxBottom = 0;

    const visit = (el) => {{
      if (!visible(el)) return;
      const r = el.getBoundingClientRect();
      maxBottom = Math.max(maxBottom, r.bottom + scrollY);
    }};

    visit(scanRoot);
    scanRoot.querySelectorAll(
      "section, article, main, img, video, picture, [data-testid], [id^='comp-']"
    ).forEach(visit);

    const height = Math.ceil(maxBottom + 4);
    if (height > 0) {{
      document.documentElement.dataset.platzbuchungContentHeight = String(height);
    }}
    return height;
  }}

  function run() {{ measure(); }}

  if (document.readyState === "loading") {{
    document.addEventListener("DOMContentLoaded", run);
  }} else {{
    run();
  }}
  window.addEventListener("load", run);
  [400, 1200, 2500].forEach((ms) => setTimeout(run, ms));
}})();
</script>
"""


def fetch_club_news_embed_html() -> str:
    now = time.time()
    if (
        _cache["html"]
        and _cache.get("version") == 6
        and now - _cache["fetched_at"] < CLUB_NEWS_CACHE_SECONDS
    ):
        return _cache["html"]

    with httpx.Client(timeout=20.0, follow_redirects=True) as client:
        response = client.get(
            CLUB_NEWS_URL,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                ),
                "Accept": "text/html,application/xhtml+xml",
            },
        )
        response.raise_for_status()
        html = response.text

    html = re.sub(
        r"<meta[^>]+http-equiv=[\"']?X-Frame-Options[\"']?[^>]*>",
        "",
        html,
        flags=re.IGNORECASE,
    )
    html = re.sub(
        r"<meta[^>]+http-equiv=[\"']?Content-Security-Policy[\"']?[^>]*>",
        "",
        html,
        flags=re.IGNORECASE,
    )

    site_width = detect_site_width(html)
    embed_scale = CLUB_NEWS_EMBED_SCALE
    inject = f"{_BASE_TAG}{_kiosk_style(site_width, embed_scale)}"
    if "<head>" in html:
        html = html.replace("<head>", f"<head>{inject}", 1)
    elif "<HEAD>" in html:
        html = html.replace("<HEAD>", f"<HEAD>{inject}", 1)
    else:
        html = inject + html

    _cache["html"] = html
    _cache["fetched_at"] = now
    _cache["site_width"] = site_width
    _cache["embed_scale"] = embed_scale
    return html


def get_club_news_meta() -> dict:
    site_width = _cache.get("site_width", CLUB_NEWS_SITE_WIDTH)
    embed_scale = _cache.get("embed_scale", CLUB_NEWS_EMBED_SCALE)
    return {
        "source_url": CLUB_NEWS_URL,
        "embed_path": "/api/club-news/page",
        "site_width": site_width,
        "embed_scale": embed_scale,
        "display_width": round(site_width * embed_scale),
    }
