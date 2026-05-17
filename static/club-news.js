document.addEventListener("DOMContentLoaded", () => {
  const cfg = window.APP_CONFIG || {};
  const panel = document.querySelector(".news-panel");
  const scaler = document.getElementById("club-news-scaler");
  const frame = document.getElementById("club-news-frame");
  if (!panel || !scaler || !frame) return;

  const fallbackWidth =
    Math.round(
      (Number(cfg.clubNewsSiteWidth) || 980) * (Number(cfg.clubNewsEmbedScale) || 0.6),
    ) || 588;

  let lastAppliedHeight = 0;

  function isVisible(el, view) {
    const style = view.getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden" || Number(style.opacity) === 0) {
      return false;
    }
    const rect = el.getBoundingClientRect();
    return rect.width > 2 && rect.height > 2;
  }

  function measureContentHeight(doc) {
    const root = doc.documentElement;
    const fromScript = Number(root.dataset.platzbuchungContentHeight);
    if (fromScript > 0) {
      return Math.ceil(fromScript);
    }

    const view = doc.defaultView;
    const scrollY = view.scrollY || root.scrollTop || 0;
    const roots = ["SITE_PAGES", "PAGES_CONTAINER", "site-root", "masterPage"]
      .map((id) => doc.getElementById(id))
      .filter(Boolean);
    const scanRoot = roots[0] || doc.body;
    let maxBottom = 0;

    const visit = (el) => {
      if (!isVisible(el, view)) return;
      const rect = el.getBoundingClientRect();
      maxBottom = Math.max(maxBottom, rect.bottom + scrollY);
    };

    visit(scanRoot);
    scanRoot
      .querySelectorAll(
        "section, article, main, img, video, picture, [data-testid], [id^='comp-']",
      )
      .forEach(visit);

    if (maxBottom > 0) {
      return Math.ceil(maxBottom + 4);
    }

    return 0;
  }

  function measureEmbeddedSize() {
    try {
      const doc = frame.contentDocument;
      const root = doc?.documentElement;
      if (!root) {
        return { width: fallbackWidth, height: 0 };
      }

      const layoutWidth = Number(root.dataset.platzbuchungLayoutWidth) || 0;
      const embedScale = Number(root.dataset.platzbuchungEmbedScale) || 0;
      const measuredWidth = Math.ceil(
        root.getBoundingClientRect().width || root.clientWidth || 0,
      );
      const width =
        measuredWidth > 0
          ? measuredWidth
          : layoutWidth > 0 && embedScale > 0
            ? Math.ceil(layoutWidth * embedScale)
            : fallbackWidth;

      const height = measureContentHeight(doc);

      return { width, height: height > 0 ? height : 0 };
    } catch {
      return { width: fallbackWidth, height: 0 };
    }
  }

  function setPanelWidth(contentWidth) {
    const width = Math.max(1, Math.ceil(contentWidth));
    panel.style.flex = `0 0 ${width}px`;
    panel.style.width = `${width}px`;
    panel.style.maxWidth = "100%";
    panel.classList.add("news-panel--sized");
    panel.style.setProperty("--club-news-content-width", `${width}px`);
    window.dispatchEvent(
      new CustomEvent("club-news-layout", { detail: { width } }),
    );
  }

  function applyLayout() {
    const { width, height } = measureEmbeddedSize();
    if (height <= 0) return;

    if (Math.abs(height - lastAppliedHeight) < 2 && lastAppliedHeight > 0) {
      return;
    }
    lastAppliedHeight = height;

    setPanelWidth(width);

    frame.style.width = `${width}px`;
    frame.style.height = `${height}px`;
    frame.style.margin = "0";
    frame.style.zoom = "";
    frame.style.transform = "";

    scaler.style.width = `${width}px`;
    scaler.style.height = `${height}px`;
  }

  function scheduleMeasure(attemptsLeft) {
    applyLayout();
    if (attemptsLeft > 0) {
      setTimeout(() => scheduleMeasure(attemptsLeft - 1), 500);
    }
  }

  setPanelWidth(fallbackWidth);

  frame.addEventListener("load", () => scheduleMeasure(6));
  window.addEventListener("resize", applyLayout);
});
