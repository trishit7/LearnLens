/* LearnLens interaction layer.
   Loads after mock_data.js and app.js. app.js owns data, tabs and charts;
   this file adds motion, pointer effects and keyboard polish on top. */
(function () {
  "use strict";

  const body = document.body;
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  const tabButtons = Array.from(document.querySelectorAll(".tab-btn[data-tab]"));

  /* ------------------------------------------------------------------
     1. Animated numbers (count-up). Also used by app.js through setText().
  ------------------------------------------------------------------ */
  const NUMBER_PATTERN = /^([^\d]*?)(\d[\d,]*(?:\.\d+)?)([\s\S]*)$/;

  function parseNumber(text) {
    const match = NUMBER_PATTERN.exec(String(text).trim());
    if (!match) return null;
    const raw = match[2];
    return {
      prefix: match[1],
      suffix: match[3],
      value: parseFloat(raw.replace(/,/g, "")),
      decimals: raw.includes(".") ? raw.split(".")[1].length : 0,
      commas: raw.includes(",")
    };
  }

  function formatNumber(parts, value) {
    const numStr = parts.commas
      ? value.toLocaleString("en-US", { minimumFractionDigits: parts.decimals, maximumFractionDigits: parts.decimals })
      : value.toFixed(parts.decimals);
    return `${parts.prefix}${numStr}${parts.suffix}`;
  }

  function tweenText(el, nextText, fromZero) {
    if (el._tweenFrame) cancelAnimationFrame(el._tweenFrame);
    el.dataset.final = nextText;

    const next = parseNumber(nextText);
    const isShort = nextText.length <= 28;
    if (reduceMotion || !next || !isShort) {
      el.textContent = nextText;
      return;
    }

    const previous = fromZero ? null : parseNumber(el.textContent);
    const from = previous ? previous.value : 0;
    if (from === next.value) {
      el.textContent = nextText;
      return;
    }

    const duration = 700;
    const startTime = performance.now();

    function frame(now) {
      const t = Math.min(1, (now - startTime) / duration);
      const eased = 1 - Math.pow(1 - t, 3);
      if (t < 1) {
        el.textContent = formatNumber(next, from + (next.value - from) * eased);
        el._tweenFrame = requestAnimationFrame(frame);
      } else {
        el.textContent = el.dataset.final;
        el._tweenFrame = 0;
      }
    }
    el._tweenFrame = requestAnimationFrame(frame);
  }

  const COUNTER_SELECTOR = ".kpi-value, .qm-value, .sm-proj, .impact-stat strong";

  function replayCounters(scope) {
    (scope || document).querySelectorAll(COUNTER_SELECTOR).forEach(function (el) {
      const target = el.dataset.final || el.textContent;
      if (!parseNumber(target)) return;
      tweenText(el, target, true);
    });
  }

  // Homepage stats count up the first time they scroll into view.
  const impactStrip = document.querySelector(".impact-strip");
  if (impactStrip && "IntersectionObserver" in window && !reduceMotion) {
    const stripObserver = new IntersectionObserver(function (entries, observer) {
      if (!entries[0].isIntersecting) return;
      replayCounters(impactStrip);
      observer.disconnect();
    }, { threshold: 0.5 });
    stripObserver.observe(impactStrip);
  }

  /* ------------------------------------------------------------------
     2. Header state, scroll progress bar and back-to-top button
  ------------------------------------------------------------------ */
  const progressBar = document.getElementById("scrollProgress");
  const backToTop = document.getElementById("backToTop");
  let scrollQueued = false;

  function updateScroll() {
    scrollQueued = false;
    const y = window.scrollY;
    const max = document.documentElement.scrollHeight - window.innerHeight;
    body.classList.toggle("is-scrolled", y > 12);
    if (progressBar) progressBar.style.transform = "scaleX(" + (max > 0 ? Math.min(1, y / max) : 0) + ")";
    if (backToTop) backToTop.classList.toggle("is-visible", y > 600);
    if (typeof scrollEffects === "function") scrollEffects();
  }

  window.addEventListener("scroll", function () {
    if (!scrollQueued) {
      scrollQueued = true;
      requestAnimationFrame(updateScroll);
    }
  }, { passive: true });
  window.addEventListener("resize", updateScroll, { passive: true });

  if (backToTop) {
    backToTop.addEventListener("click", function () {
      window.scrollTo({ top: 0, behavior: reduceMotion ? "auto" : "smooth" });
    });
  }

  /* ------------------------------------------------------------------
     3. Tabs: arrow-key navigation (click handling stays in app.js)
  ------------------------------------------------------------------ */
  tabButtons.forEach(function (button, index) {
    button.addEventListener("keydown", function (event) {
      const keys = ["ArrowRight", "ArrowDown", "ArrowLeft", "ArrowUp", "Home", "End"];
      if (!keys.includes(event.key)) return;
      event.preventDefault();
      let next = index;
      if (event.key === "ArrowRight" || event.key === "ArrowDown") next = (index + 1) % tabButtons.length;
      if (event.key === "ArrowLeft" || event.key === "ArrowUp") next = (index - 1 + tabButtons.length) % tabButtons.length;
      if (event.key === "Home") next = 0;
      if (event.key === "End") next = tabButtons.length - 1;
      tabButtons[next].focus();
      tabButtons[next].click();
    });
  });

  // Feature cards already have inline onclick handlers; make them keyboard friendly.
  document.querySelectorAll(".feature-card[onclick]").forEach(function (card) {
    card.setAttribute("role", "button");
    card.setAttribute("tabindex", "0");
    card.addEventListener("keydown", function (event) {
      if (event.key !== "Enter" && event.key !== " ") return;
      event.preventDefault();
      card.click();
    });
  });

  // Press "/" to jump to the country picker (like most data sites).
  document.addEventListener("keydown", function (event) {
    if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey) return;
    const tag = (document.activeElement && document.activeElement.tagName) || "";
    if (["INPUT", "TEXTAREA", "SELECT"].includes(tag)) return;
    const picker = document.getElementById("countrySelect");
    if (picker) {
      event.preventDefault();
      picker.focus();
    }
  });

  /* ------------------------------------------------------------------
     4. Pointer effects: card spotlight, feature-card tilt, magnetic buttons
  ------------------------------------------------------------------ */
  if (finePointer) {
    const SPOT = ".feature-card, .kpi-card, .pipeline-card, .strategy-card, .regional-card, .roadmap-phase, .quick-metric, .sim-metric-card, .mini-highlight";

    document.addEventListener("pointermove", function (event) {
      const card = event.target.closest && event.target.closest(SPOT);
      if (!card) return;
      const rect = card.getBoundingClientRect();
      const x = event.clientX - rect.left;
      const y = event.clientY - rect.top;
      card.style.setProperty("--mx", x + "px");
      card.style.setProperty("--my", y + "px");

      if (!reduceMotion && card.classList.contains("feature-card")) {
        const rx = ((y / rect.height) - 0.5) * -6;
        const ry = ((x / rect.width) - 0.5) * 6;
        card.classList.add("is-tilting");
        card.style.transform = "perspective(900px) rotateX(" + rx.toFixed(2) + "deg) rotateY(" + ry.toFixed(2) + "deg) translateY(-5px)";
      }
    });

    document.addEventListener("pointerout", function (event) {
      const card = event.target.closest && event.target.closest(".feature-card");
      if (!card || card.contains(event.relatedTarget)) return;
      card.classList.remove("is-tilting");
      card.style.transform = "";
    });

    if (!reduceMotion) {
      document.querySelectorAll(".hero-actions .btn").forEach(function (btn) {
        btn.setAttribute("data-magnetic", "");
        btn.addEventListener("pointermove", function (event) {
          const rect = btn.getBoundingClientRect();
          const dx = (event.clientX - (rect.left + rect.width / 2)) * 0.18;
          const dy = (event.clientY - (rect.top + rect.height / 2)) * 0.28;
          btn.style.translate = dx.toFixed(1) + "px " + dy.toFixed(1) + "px";
        });
        btn.addEventListener("pointerleave", function () {
          btn.style.translate = "0 0";
        });
      });
    }
  }

  /* ------------------------------------------------------------------
     5. Simulator: filled slider tracks and active preset highlight
  ------------------------------------------------------------------ */
  const sliders = Array.from(document.querySelectorAll('input[type="range"]'));
  const presets = Array.from(document.querySelectorAll(".preset-btn"));

  function syncSliders() {
    sliders.forEach(function (slider) {
      const min = Number(slider.min || 0);
      const max = Number(slider.max || 100);
      const pct = ((Number(slider.value) - min) / (max - min)) * 100;
      slider.style.setProperty("--fill", pct + "%");
    });

    const retention = document.getElementById("retentionSlider");
    const reusable = document.getElementById("reusableSlider");
    if (!retention || !reusable) return;
    presets.forEach(function (btn) {
      const match = btn.dataset.ret === retention.value && btn.dataset.reu === reusable.value;
      btn.classList.toggle("is-active", match);
      btn.setAttribute("aria-pressed", String(match));
    });
  }

  sliders.forEach(function (slider) { slider.addEventListener("input", syncSliders); });
  // app.js sets slider values when a preset is clicked, so read them after its handler runs.
  presets.forEach(function (btn) {
    btn.addEventListener("click", function () { requestAnimationFrame(syncSliders); });
  });
  syncSliders();

  /* ------------------------------------------------------------------
     6. Hooks that app.js calls
  ------------------------------------------------------------------ */
  function onTabChange(tab) {
    const panel = document.getElementById("tab-" + tab);
    if (panel) replayCounters(panel);
    if (dotsNav) dotsNav.classList.toggle("is-hidden", tab !== "home");
    requestAnimationFrame(function () {
      if (window.LearnLensGallery) window.LearnLensGallery.refresh();
      updateScroll();
    });
  }

  function onCountryChange() {}

  /* ------------------------------------------------------------------
     7. Scroll-driven storytelling (home page) and section reveals
  ------------------------------------------------------------------ */
  const clamp = function (n, lo, hi) { return Math.min(hi, Math.max(lo, n)); };
  const hero = document.querySelector(".hero-gallery");
  const homePanel = document.getElementById("tab-home");
  const header = document.querySelector(".app-header");

  // Home layout: the hero (logo + tagline) stays pinned and the rest of the page
  // slides up over it as you scroll, like the Walton Family Foundation site.
  if (homePanel && hero && !homePanel.querySelector(".home-story")) {
    const story = document.createElement("div");
    story.className = "home-story";
    let node = hero.nextElementSibling;
    while (node) {
      const next = node.nextElementSibling;
      story.appendChild(node);
      node = next;
    }
    homePanel.appendChild(story);
  }

  function measureHeader() {
    if (header) document.documentElement.style.setProperty("--hdr", header.offsetHeight + "px");
  }
  measureHeader();
  window.addEventListener("resize", measureHeader, { passive: true });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(measureHeader);
  const dotsNav = document.getElementById("sectionDots");

  // 7a. Word-by-word text reveal: words light up as the paragraph scrolls into view.
  const wordBlocks = [];
  document.querySelectorAll(".home-section-head .section-desc, .editorial-split .split-left > p").forEach(function (block) {
    const words = block.textContent.trim().split(/\s+/);
    block.textContent = "";
    block.classList.add("word-reveal");
    const spans = words.map(function (word, i) {
      const span = document.createElement("span");
      span.className = "w";
      span.textContent = word;
      block.appendChild(span);
      if (i < words.length - 1) block.appendChild(document.createTextNode(" "));
      return span;
    });
    wordBlocks.push({ el: block, spans: spans, lit: -1 });
  });

  // 7b. Staggered entrance for groups of cards.
  const STAGGER_GROUPS = ".summary-grid, .pipeline-grid, .split-right, .impact-strip, .regional-grid, .kpi-grid, .quick-metrics-grid, .sim-cards-grid, .roadmap-grid, .tiers-legend-grid";
  const staggerGroups = Array.from(document.querySelectorAll(STAGGER_GROUPS));
  staggerGroups.forEach(function (group) {
    group.classList.add("reveal-stagger");
    Array.from(group.children).forEach(function (child, i) { child.style.setProperty("--i", i); });
  });

  // 7c. Cards in every tab fade up as they scroll into view (the first block of each tab shows immediately).
  const sectionTargets = [];
  document.querySelectorAll(".tab-panel").forEach(function (panel) {
    if (panel.id === "tab-home") return;
    Array.from(panel.children).slice(1).forEach(function (child) {
      child.classList.add("scroll-reveal");
      sectionTargets.push(child);
    });
  });

  if ("IntersectionObserver" in window && !reduceMotion) {
    const revealObserver = new IntersectionObserver(function (entries, observer) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("is-in", "is-visible");
        observer.unobserve(entry.target);
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -8% 0px" });
    staggerGroups.concat(sectionTargets).forEach(function (el) { revealObserver.observe(el); });
  } else {
    staggerGroups.forEach(function (el) { el.classList.add("is-in"); });
    sectionTargets.forEach(function (el) { el.classList.add("is-visible"); });
  }

  // 7d. Pipeline: progress line draws itself and each step lights up in turn.
  const pipeline = document.querySelector(".pipeline-grid");
  const pipelineCards = pipeline ? Array.from(pipeline.querySelectorAll(".pipeline-card")) : [];
  if (reduceMotion && pipeline) {
    pipeline.style.setProperty("--pp", 1);
    pipelineCards.forEach(function (c) { c.classList.add("is-lit"); });
  }

  // 7e. Side dots (scroll-spy) for the home page sections.
  const spySections = [];
  if (homePanel && dotsNav) {
    const add = function (el, label) { if (el) spySections.push({ el: el, label: label }); };
    add(hero, "Home");
    homePanel.querySelectorAll(".home-section-head").forEach(function (head) {
      const eyebrow = head.querySelector(".cursive-eyebrow");
      add(head, eyebrow ? eyebrow.textContent.trim() : "");
    });
    const split = homePanel.querySelector(".editorial-split");
    const splitEyebrow = split && split.querySelector(".eyebrow");
    add(split, splitEyebrow ? splitEyebrow.textContent.trim() : "");
    add(document.getElementById("contactSection"), "Contact Us");

    spySections.forEach(function (item) {
      const dot = document.createElement("button");
      dot.type = "button";
      dot.className = "section-dot";
      dot.setAttribute("data-label", item.label);
      dot.setAttribute("aria-label", "Go to " + item.label);
      dot.addEventListener("click", function () {
        if (item.el === hero) {
          window.scrollTo({ top: 0, behavior: reduceMotion ? "auto" : "smooth" });
        } else {
          item.el.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
        }
      });
      dotsNav.appendChild(dot);
      item.dot = dot;
    });
  }

  function scrollEffects() {
    if (!homePanel || homePanel.hidden) return;
    const vh = window.innerHeight;

    wordBlocks.forEach(function (block) {
      const top = block.el.getBoundingClientRect().top;
      const p = reduceMotion ? 1 : clamp((vh * 0.88 - top) / (vh * 0.42), 0, 1);
      const count = Math.round(p * block.spans.length);
      if (count === block.lit) return;
      block.spans.forEach(function (span, i) { span.classList.toggle("is-lit", i < count); });
      block.lit = count;
    });

    if (pipeline && !reduceMotion) {
      const top = pipeline.getBoundingClientRect().top;
      const p = clamp((vh * 0.85 - top) / (vh * 0.55), 0, 1);
      pipeline.style.setProperty("--pp", p.toFixed(3));
      pipelineCards.forEach(function (card, i) {
        card.classList.toggle("is-lit", p > i / pipelineCards.length + 0.04);
      });
    }

    let current = 0;
    spySections.forEach(function (item, i) {
      if (i > 0 && item.el.getBoundingClientRect().top <= vh * 0.4) current = i;
    });
    spySections.forEach(function (item, i) { item.dot.classList.toggle("is-active", i === current); });
  }

  updateScroll();

  window.LearnLensUI = {
    tweenText: tweenText,
    replayCounters: replayCounters,
    onTabChange: onTabChange,
    onCountryChange: onCountryChange
  };
})();
