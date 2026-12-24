/**
 * LearnLens scroll gallery (home hero)
 *
 * One scroll-pinned stage that plays in four beats as you scroll:
 *   1. heading + subheading
 *   2. photos spiral in and orbit around the heading
 *   3. ring opens outward and fades, heading lifts away
 *   4. "What We Built" heading and the four cards rise in, one by one
 *
 * Scroll position -> progress (0..1) -> transforms. Progress is eased a little
 * each frame so the motion feels smooth instead of tied 1:1 to the wheel.
 * No libraries needed. With prefers-reduced-motion the hero stays static.
 */
(function () {
  "use strict";

  const wrap = document.getElementById("heroGallery");
  if (!wrap) return;

  const stage = document.getElementById("ghStage");
  const heroText = document.getElementById("ghHero");
  const phaseB = document.getElementById("ghPhaseB");
  const head = document.getElementById("ghHead");
  const imgs = Array.from(wrap.querySelectorAll(".gh-img"));
  const cards = Array.from(wrap.querySelectorAll(".gh-card"));
  const cue = document.getElementById("scrollCue");
  const bgImg = wrap.querySelector(".gh-bg img");
  const bgVeil = document.getElementById("ghBgVeil");
  const home = document.getElementById("tab-home");

  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduceMotion) return; // static layout from CSS

  wrap.classList.add("gh-enabled");

  /* ---------- tuning ---------- */
  const T = {
    ringIn: [0.05, 0.40],     // images spiral in (staggered inside this range)
    ringDur: 0.2,             // how long each image takes to arrive
    ringOut: [0.60, 0.78],    // ring opens outward + fades
    textOut: [0.55, 0.70],    // heading lifts away
    headIn: [0.66, 0.78],
    cardsStart: 0.72,
    cardStep: 0.055,
    cardDur: 0.14,
    orbit: Math.PI * 1.1      // total ring rotation over the whole scroll
  };

  const clamp = (n, a, b) => Math.min(b, Math.max(a, n));
  const seg = (p, a, b) => clamp((p - a) / (b - a), 0, 1);
  const easeOut = (t) => 1 - Math.pow(1 - t, 3);
  const easeIn = (t) => t * t * t;
  const lerp = (a, b, t) => a + (b - a) * t;

  let rx = 0, ry = 0;
  let target = 0, current = 0, raf = 0;

  function measure() {
    const w = stage.clientWidth, h = stage.clientHeight;
    // Ellipse hugging the heading; images sit partly past the edges on purpose.
    rx = w * 0.43;
    ry = h * 0.43;
  }

  function readProgress() {
    if (!home || home.hidden || !stage.offsetHeight) return null;
    const hdr = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--hdr")) || 112;
    const rect = wrap.getBoundingClientRect();
    const total = rect.height - stage.offsetHeight;
    if (total <= 0) return 0;
    return clamp((hdr - rect.top) / total, 0, 1);
  }

  function render(p) {
    wrap.style.setProperty("--p", p.toFixed(4));

    /* Background photo: slow push-in, extra veil once the cards arrive */
    if (bgImg) bgImg.style.transform = "scale(" + (1.02 + p * 0.1).toFixed(4) + ")";
    if (bgVeil) bgVeil.style.opacity = seg(p, 0.5, 0.74).toFixed(3);

    /* 1-3. Ring */
    const n = imgs.length;
    const exit = easeIn(seg(p, T.ringOut[0], T.ringOut[1]));
    const rot = p * T.orbit;
    imgs.forEach(function (el, i) {
      const start = T.ringIn[0] + (i / n) * (T.ringIn[1] - T.ringIn[0]);
      const t = easeOut(seg(p, start, start + T.ringDur));
      const base = -Math.PI / 2 + (i / n) * Math.PI * 2;
      const angle = base + rot - (1 - t) * Math.PI * 0.8;
      const spread = (1 + (1 - t) * 0.9) * (1 + exit * 0.85);
      const x = Math.cos(angle) * rx * spread;
      const y = Math.sin(angle) * ry * spread;
      const scale = (0.35 + 0.65 * t) * (1 - 0.25 * exit);
      const tilt = -(1 - t) * 35 + Math.cos(angle) * 7;
      const opacity = t * (1 - exit);
      el.style.opacity = opacity.toFixed(3);
      el.style.transform =
        "translate3d(" + x.toFixed(1) + "px," + y.toFixed(1) + "px,0) translate(-50%,-50%) rotate(" +
        tilt.toFixed(1) + "deg) scale(" + scale.toFixed(3) + ")";
      el.style.visibility = opacity < 0.01 ? "hidden" : "";
    });

    /* heading + subheading */
    const out = seg(p, T.textOut[0], T.textOut[1]);
    const settle = seg(p, 0.05, 0.4);
    heroText.style.opacity = (1 - out).toFixed(3);
    heroText.style.transform =
      "translate3d(0," + (-out * 36).toFixed(1) + "px,0) scale(" + (1 - settle * 0.04 - out * 0.04).toFixed(3) + ")";
    heroText.style.visibility = out >= 1 ? "hidden" : "";

    /* 4. Head + cards */
    const h = easeOut(seg(p, T.headIn[0], T.headIn[1]));
    head.style.opacity = h.toFixed(3);
    head.style.transform = "translate3d(0," + ((1 - h) * 30).toFixed(1) + "px,0)";

    let anyVisible = h > 0.01;
    cards.forEach(function (card, j) {
      const s = T.cardsStart + j * T.cardStep;
      const c = easeOut(seg(p, s, s + T.cardDur));
      const dir = j % 2 ? 3 : -3;
      card.style.opacity = c.toFixed(3);
      card.style.transform =
        "translate3d(0," + ((1 - c) * 70).toFixed(1) + "px,0) rotate(" + ((1 - c) * dir).toFixed(2) +
        "deg) scale(" + lerp(0.92, 1, c).toFixed(3) + ")";
      if (c > 0.01) anyVisible = true;
    });
    // Hide the whole layer until it is needed so hidden links can't be tabbed to.
    phaseB.style.opacity = anyVisible ? "1" : "0";
    phaseB.style.visibility = anyVisible ? "visible" : "hidden";
  }

  function tick() {
    raf = 0;
    const diff = target - current;
    current = Math.abs(diff) < 0.0004 ? target : current + diff * 0.14;
    render(current);
    if (current !== target) raf = requestAnimationFrame(tick);
  }

  function onScroll() {
    const p = readProgress();
    if (p === null) return;
    target = p;
    if (!raf) raf = requestAnimationFrame(tick);
  }

  // Jump straight to the right frame (page load, tab switch, resize).
  function refresh() {
    measure();
    const p = readProgress();
    if (p === null) return;
    target = current = p;
    render(p);
  }

  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", refresh, { passive: true });
  if ("ResizeObserver" in window) new ResizeObserver(refresh).observe(stage);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(refresh);

  if (cue) {
    cue.addEventListener("click", function () {
      window.scrollBy({ top: window.innerHeight * 0.9, behavior: "smooth" });
    });
  }

  window.LearnLensGallery = { refresh: refresh };
  refresh();
})();
