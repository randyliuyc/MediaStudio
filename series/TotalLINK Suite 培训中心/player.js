"use strict";

(function () {
  const registry = window.academyRegistry;
  if (!registry || !registry.products.length) return;

  const params = new URLSearchParams(location.search);
  if (params.get("embed") === "1") {
    document.documentElement.classList.add("embed-mode");
  }

  const STORAGE_KEY = "totallink_academy_progress_v1";
  const SPEED_KEY = "totallink_academy_speed_v1";
  const SPEED_RATES = [0.75, 1, 1.25, 1.5, 2];
  const byId = id => document.getElementById(id);
  const make = (tag, text, className) => {
    const el = document.createElement(tag);
    if (text) el.textContent = text;
    if (className) el.className = className;
    return el;
  };
  const fmtClock = seconds => {
    if (!isFinite(seconds) || seconds < 0) seconds = 0;
    const whole = Math.round(seconds);
    return [Math.floor(whole / 60), whole % 60].map(n => String(n).padStart(2, "0")).join(":");
  };
  const fmtMins = seconds => Math.max(1, Math.round(seconds / 60));

  const ICONS = {
    play: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.2v13.6L19 12z" fill="currentColor"/></svg>',
    pause: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="6.5" y="5" width="4" height="14" rx="1" fill="currentColor"/><rect x="13.5" y="5" width="4" height="14" rx="1" fill="currentColor"/></svg>',
    volume: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9.3v5.4h3.6L12.5 19V5L7.6 9.3z" fill="currentColor"/><path d="M15.6 9.2a4 4 0 010 5.6M18.2 6.6a7.7 7.7 0 010 10.8" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>',
    muted: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9.3v5.4h3.6L12.5 19V5L7.6 9.3z" fill="currentColor"/><path d="M15.5 9.5l5 5M20.5 9.5l-5 5" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"/></svg>',
    theater: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2.5" y="5" width="19" height="14" rx="2"/><path d="M7.5 12h9M7.5 12l2.4-2.4M7.5 12l2.4 2.4M16.5 12l-2.4-2.4M16.5 12l-2.4 2.4"/></svg>',
    expand: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg>',
    compress: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 4v5H4M15 4v5h5M9 20v-5H4M15 20v-5h5"/></svg>',
    playSmall: '<svg viewBox="0 0 12 12" aria-hidden="true"><path d="M3 1.6v8.8L10.6 6z" fill="currentColor"/></svg>',
    pathDefault: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7.5v5l3 2"/></svg>',
    pathProduction: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 21V11l6 3v-3l6 3V5h6v16z"/><path d="M7 17.5h1.5M12 17.5h1.5M17 17.5h1.5"/></svg>',
    pathPresales: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/></svg>',
    pathUser: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="8" r="3.5"/><path d="M5 20c.8-3.6 3.6-5.5 7-5.5s6.2 1.9 7 5.5"/></svg>',
    pathSupervisor: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 19v-6M10 19V6M16 19v-9M21 19H3"/></svg>',
    pathAdmin: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l7 3v5c0 4.5-3 8-7 10-4-2-7-5.5-7-10V6z"/><path d="M9 12l2 2 4-4"/></svg>',
    pathConsultant: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 13a8 8 0 0116 0"/><rect x="3" y="12" width="4" height="6" rx="1.5"/><rect x="17" y="12" width="4" height="6" rx="1.5"/><path d="M19 18c0 1.7-1.6 3-4 3h-2"/></svg>',
    pathOps: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9l3 3-3 3M12 15h5"/></svg>'
  };
  const PATH_ICONS = {
    production: ICONS.pathProduction,
    presales: ICONS.pathPresales,
    user: ICONS.pathUser,
    supervisor: ICONS.pathSupervisor,
    admin: ICONS.pathAdmin,
    consultant: ICONS.pathConsultant,
    ops: ICONS.pathOps
  };

  function thumbSrc(lesson) {
    return "assets/thumbs/" + encodeURIComponent(lesson.id) + ".jpg";
  }
  function makeThumb(lesson, className, width, height) {
    const img = document.createElement("img");
    img.className = className;
    img.src = thumbSrc(lesson);
    img.alt = "";
    img.width = width;
    img.height = height;
    img.loading = "lazy";
    img.decoding = "async";
    img.addEventListener("error", () => img.remove(), { once: true });
    return img;
  }

  // Flatten all registered products into unified lesson catalog
  const allLessons = [];
  const productById = new Map();
  for (const product of registry.products) {
    productById.set(product.id, product);
    for (const lesson of product.lessons) {
      allLessons.push(Object.assign({}, lesson, {
        productId: product.id,
        productCode: product.code,
        mediaPath: lesson.mediaPath || product.mediaPath || product.code,
        mediaVersion: lesson.mediaVersion || product.mediaVersion || "",
        productName: product.name,
        reviewFolder: lesson.reviewFolder || product.reviewFolder
      }));
    }
  }
  const lessonById = new Map(allLessons.map(l => [l.id, l]));
  const pathById = new Map(registry.paths.map(p => [p.id, p]));

  // LocalStorage progress (safe fallback if storage disabled)
  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw);
        return {
          completed: new Set(Array.isArray(parsed.completed) ? parsed.completed : []),
          positions: parsed.positions && typeof parsed.positions === "object" ? parsed.positions : {},
          lastLesson: typeof parsed.lastLesson === "string" ? parsed.lastLesson : null
        };
      }
    } catch (_) {}
    return { completed: new Set(), positions: {}, lastLesson: null };
  }

  function saveState() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify({
        completed: [...progress.completed],
        positions: progress.positions,
        lastLesson: progress.lastLesson
      }));
    } catch (_) {}
  }

  const progress = loadState();
  let savedSpeed = 1;
  try {
    const rawSpeed = parseFloat(localStorage.getItem(SPEED_KEY));
    if (SPEED_RATES.includes(rawSpeed)) savedSpeed = rawSpeed;
  } catch (_) {}
  let selectedProduct = registry.products.length > 1 ? "all" : registry.products[0].id;
  let activePathId = null;
  let current = null;
  let visibleLessons = [];
  let chapterButtons = [];
  let lastSavedSec = 0;

  const video = byId("media");
  const roleSelect = byId("role");
  const typeSelect = byId("type");
  const searchInput = byId("search");
  const resetBtn = byId("reset-filters");
  const prevBtn = byId("prev-lesson");
  const nextBtn = byId("next-lesson");
  const doneBtn = byId("toggle-done");

  // Video controls
  const frame = byId("video-frame");
  const learning = byId("learning");
  const playerSection = byId("player");
  const bigPlay = byId("big-play");
  const playBtn = byId("vctrl-play");
  const muteBtn = byId("vctrl-mute");
  const speedSel = byId("vctrl-speed");
  const theaterBtn = byId("vctrl-theater");
  const fsBtn = byId("vctrl-fullscreen");
  const seek = byId("vctrl-seek");
  const fill = byId("vctrl-fill");
  const bufferBar = byId("vctrl-buffer");
  const curEl = byId("vctrl-cur");
  const durEl = byId("vctrl-dur");
  const ticks = byId("vctrl-ticks");
  let hideTimer = 0;
  let scrubbing = false;

  playBtn.innerHTML = ICONS.play;
  playBtn.title = "播放 / 暂停";
  muteBtn.innerHTML = ICONS.volume;
  muteBtn.title = "静音";
  theaterBtn.innerHTML = ICONS.theater;
  theaterBtn.title = "剧场模式";
  fsBtn.innerHTML = ICONS.expand;
  fsBtn.title = "全屏";
  speedSel.value = String(savedSpeed);

  function videoDuration() {
    return isFinite(video.duration) && video.duration > 0 ? video.duration : (current && current.seconds) || 0;
  }
  function isPlaying() {
    return !video.paused && !video.ended;
  }
  function applySpeed(rate) {
    video.defaultPlaybackRate = rate;
    video.playbackRate = rate;
  }
  applySpeed(savedSpeed);

  function updateBigPlay() {
    const atStart = video.currentTime < 0.05;
    bigPlay.hidden = !(video.paused && (atStart || video.ended));
    bigPlay.setAttribute("aria-label", video.ended ? "重新播放本课视频" : "播放本课视频");
  }
  function scheduleHide() {
    clearTimeout(hideTimer);
    if (!isPlaying()) return;
    hideTimer = setTimeout(() => frame.classList.add("idle"), 2600);
  }
  function wake() {
    frame.classList.remove("idle");
    scheduleHide();
  }
  function syncPlayUI() {
    const playing = isPlaying();
    playBtn.innerHTML = playing ? ICONS.pause : ICONS.play;
    playBtn.setAttribute("aria-label", playing ? "暂停" : "播放");
    frame.classList.toggle("is-playing", playing);
    if (playing) {
      scheduleHide();
    } else {
      clearTimeout(hideTimer);
      frame.classList.remove("idle");
    }
    updateBigPlay();
  }
  function updateDurationUI() {
    durEl.textContent = fmtClock(videoDuration());
  }
  function syncTimeUI() {
    const d = videoDuration();
    const t = video.currentTime || 0;
    const pct = d ? Math.min(100, Math.max(0, (t / d) * 100)) : 0;
    if (!scrubbing) {
      fill.style.width = pct.toFixed(2) + "%";
      seek.value = String(Math.round(pct * 10));
      curEl.textContent = fmtClock(t);
    }
    updateBigPlay();
  }
  function syncMuteUI() {
    muteBtn.innerHTML = video.muted ? ICONS.muted : ICONS.volume;
    muteBtn.setAttribute("aria-pressed", String(video.muted));
    const label = video.muted ? "取消静音" : "静音";
    muteBtn.setAttribute("aria-label", label);
    muteBtn.title = label;
  }
  function fullscreenTarget() {
    return document.fullscreenElement || document.webkitFullscreenElement || null;
  }
  function syncFullscreenUI() {
    const on = fullscreenTarget() === frame;
    fsBtn.innerHTML = on ? ICONS.compress : ICONS.expand;
    const label = on ? "退出全屏" : "全屏";
    fsBtn.setAttribute("aria-label", label);
    fsBtn.title = label;
  }
  function renderTicks(lesson) {
    ticks.replaceChildren();
    const total = (lesson && lesson.seconds) || 0;
    if (!total || !lesson.chapters) return;
    for (const [sec] of lesson.chapters) {
      if (sec <= 0.2 || sec >= total) continue;
      const mark = document.createElement("i");
      mark.style.left = Math.min(100, Math.max(0, (sec / total) * 100)).toFixed(2) + "%";
      ticks.append(mark);
    }
  }
  function resetControlsForLesson(lesson) {
    clearTimeout(hideTimer);
    scrubbing = false;
    frame.classList.remove("is-playing", "idle");
    fill.style.width = "0%";
    bufferBar.style.width = "0%";
    seek.value = "0";
    curEl.textContent = "0:00";
    durEl.textContent = fmtClock(lesson.seconds || 0);
    renderTicks(lesson);
    playBtn.innerHTML = ICONS.play;
    playBtn.setAttribute("aria-label", "播放");
    bigPlay.hidden = false;
  }

  function togglePlay() {
    if (video.paused || video.ended) {
      if (video.ended) video.currentTime = 0;
      video.play().catch(() => {});
    } else {
      video.pause();
    }
  }
  function jump(delta) {
    if (!video.readyState || !videoDuration()) return;
    video.currentTime = Math.min(videoDuration(), Math.max(0, video.currentTime + delta));
    wake();
  }
  function toggleFullscreen() {
    if (fullscreenTarget()) {
      const exit = document.exitFullscreen || document.webkitExitFullscreen;
      if (exit) {
        const result = exit.call(document);
        if (result && result.catch) result.catch(() => {});
      }
    } else {
      const enter = frame.requestFullscreen || frame.webkitRequestFullscreen;
      if (enter) {
        const result = enter.call(frame);
        if (result && result.catch) result.catch(() => {});
      }
    }
  }
  function setTheater(on) {
    learning.classList.toggle("theater", on);
    theaterBtn.setAttribute("aria-pressed", String(on));
    const label = on ? "退出剧场模式" : "剧场模式";
    theaterBtn.setAttribute("aria-label", label);
    theaterBtn.title = label;
    if (on) playerSection.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  playBtn.addEventListener("click", togglePlay);
  bigPlay.addEventListener("click", togglePlay);
  video.addEventListener("click", togglePlay);
  muteBtn.addEventListener("click", () => { video.muted = !video.muted; syncMuteUI(); });
  theaterBtn.addEventListener("click", () => setTheater(!learning.classList.contains("theater")));
  fsBtn.addEventListener("click", toggleFullscreen);
  speedSel.addEventListener("change", () => {
    const rate = parseFloat(speedSel.value);
    savedSpeed = SPEED_RATES.includes(rate) ? rate : 1;
    applySpeed(savedSpeed);
    try { localStorage.setItem(SPEED_KEY, String(savedSpeed)); } catch (_) {}
  });
  seek.addEventListener("input", () => {
    const d = videoDuration();
    if (!d) return;
    scrubbing = true;
    const value = Number(seek.value);
    const t = (value / 1000) * d;
    fill.style.width = (value / 10).toFixed(2) + "%";
    curEl.textContent = fmtClock(t);
    if (video.readyState) {
      byId("seek-error").hidden = true;
      video.currentTime = t;
      if (current) highlightActiveChapter(t);
    } else {
      byId("seek-error").hidden = false;
    }
  });
  seek.addEventListener("change", () => { scrubbing = false; });
  frame.addEventListener("pointermove", wake);
  frame.addEventListener("pointerdown", wake);
  frame.addEventListener("focusin", wake);
  frame.addEventListener("pointerleave", () => {
    if (!isPlaying()) return;
    clearTimeout(hideTimer);
    hideTimer = setTimeout(() => frame.classList.add("idle"), 600);
  });
  frame.addEventListener("keydown", ev => {
    const target = ev.target;
    if (target === seek) {
      if (ev.key === "ArrowLeft" || ev.key === "ArrowRight") {
        ev.preventDefault();
        jump(ev.key === "ArrowRight" ? 5 : -5);
      }
      return;
    }
    if (target.closest("button, select, a, input, textarea")) return;
    if (ev.key === " " || ev.key === "k" || ev.key === "K") {
      ev.preventDefault();
      togglePlay();
    } else if (ev.key === "ArrowLeft") {
      ev.preventDefault();
      jump(-5);
    } else if (ev.key === "ArrowRight") {
      ev.preventDefault();
      jump(5);
    } else if (ev.key === "m" || ev.key === "M") {
      ev.preventDefault();
      video.muted = !video.muted;
      syncMuteUI();
    } else if (ev.key === "f" || ev.key === "F") {
      ev.preventDefault();
      toggleFullscreen();
    }
  });
  video.addEventListener("play", syncPlayUI);
  video.addEventListener("pause", syncPlayUI);
  video.addEventListener("ended", () => { syncPlayUI(); syncTimeUI(); });
  video.addEventListener("loadedmetadata", updateDurationUI);
  video.addEventListener("durationchange", updateDurationUI);
  video.addEventListener("volumechange", syncMuteUI);
  video.addEventListener("timeupdate", syncTimeUI);
  video.addEventListener("progress", () => {
    const d = video.duration;
    if (!isFinite(d) || !d || !video.buffered.length) return;
    let end = 0;
    for (let i = 0; i < video.buffered.length; i++) {
      if (video.buffered.start(i) <= video.currentTime + 0.5) end = Math.max(end, video.buffered.end(i));
    }
    bufferBar.style.width = Math.min(100, (end / d) * 100).toFixed(2) + "%";
  });
  document.addEventListener("fullscreenchange", syncFullscreenUI);
  document.addEventListener("webkitfullscreenchange", syncFullscreenUI);
  syncMuteUI();

  if (window.innerWidth <= 860) {
    byId("chapters-box").open = false;
  }

  // Keep in-page anchors and theater scrolling clear of the sticky header at any width.
  const mastEl = document.querySelector(".mast");
  function syncMastHeight() {
    if (mastEl) document.documentElement.style.setProperty("--mast-h", mastEl.offsetHeight + "px");
  }
  syncMastHeight();
  window.addEventListener("resize", syncMastHeight);

  function getScopeLessons() {
    if (selectedProduct === "all") return allLessons;
    if (selectedProduct === "overview") return allLessons.filter(l => l.overview);
    return allLessons.filter(l => l.productId === selectedProduct);
  }

  function selectProductTab(id) {
    selectedProduct = id;
    activePathId = null;
    renderProductTabs();
    populateFilters();
    renderCatalog();
    updatePathUI();
  }

  function renderProductTabs() {
    const container = byId("product-tabs");
    container.innerHTML = "";
    const tabs = [];
    if (registry.products.length > 1) {
      tabs.push({ id: "all", label: "全部课程", count: allLessons.length });
    }
    for (const p of registry.products) {
      tabs.push({ id: p.id, label: p.name, count: p.lessons.length });
    }
    for (const t of tabs) {
      const btn = make("button", "", "product-tab");
      btn.type = "button";
      btn.setAttribute("role", "tab");
      btn.setAttribute("aria-selected", String(t.id === selectedProduct));
      btn.append(document.createTextNode(t.label), make("span", t.count + " 课", "tab-count"));
      btn.addEventListener("click", () => selectProductTab(t.id));
      container.append(btn);
    }
    const overviews = allLessons.filter(l => l.overview);
    if (registry.products.length > 1 && overviews.length) {
      const divider = make("span", "", "tab-divider");
      divider.setAttribute("aria-hidden", "true");
      container.append(divider);
      const btn = make("button", "", "product-tab shortcut");
      btn.type = "button";
      btn.setAttribute("role", "tab");
      btn.setAttribute("aria-selected", String(selectedProduct === "overview"));
      btn.title = "直达产品全景导览课（跨模块精选，不计入模块课数）";
      const icon = make("span", "", "tab-icon");
      icon.innerHTML = ICONS.playSmall;
      btn.append(icon, document.createTextNode("售前全景导览"));
      btn.addEventListener("click", () => selectProductTab("overview"));
      container.append(btn);
    }
    updateModuleSummary();
  }

  function updateModuleSummary() {
    const scope = getScopeLessons();
    const totalSec = scope.reduce((s, l) => s + (l.seconds || 0), 0);
    const prod = productById.get(selectedProduct);
    const prefix = prod ? prod.subtitle + " · " : selectedProduct === "overview" ? "面向售前介绍与新用户入门 · " : "全套模块 · ";
    byId("module-summary").textContent = prefix + "共 " + scope.length + " 课 · 约 " + fmtMins(totalSec) + " 分钟";
  }

  function populateFilters() {
    const scope = getScopeLessons();
    const prevRole = roleSelect.value;
    const prevType = typeSelect.value;

    roleSelect.innerHTML = '<option value="">全部角色</option>';
    for (const role of new Set(scope.flatMap(l => l.roles))) {
      roleSelect.add(new Option(role, role));
    }
    if ([...roleSelect.options].some(o => o.value === prevRole)) roleSelect.value = prevRole;

    typeSelect.innerHTML = '<option value="">全部课型</option>';
    for (const key of new Set(scope.map(l => l.type))) {
      typeSelect.add(new Option(registry.types[key] || key, key));
    }
    if ([...typeSelect.options].some(o => o.value === prevType)) typeSelect.value = prevType;
  }

  function getSequenceLessons() {
    if (activePathId && pathById.has(activePathId)) {
      return pathById.get(activePathId).lessons.map(id => lessonById.get(id)).filter(Boolean);
    }
    return visibleLessons.length ? visibleLessons : getScopeLessons();
  }

  function updateNavButtons() {
    const seq = getSequenceLessons();
    const idx = current ? seq.findIndex(l => l.id === current.id) : -1;
    const prev = idx > 0 ? seq[idx - 1] : null;
    const next = idx >= 0 && idx < seq.length - 1 ? seq[idx + 1] : null;

    prevBtn.disabled = !prev;
    prevBtn.title = prev ? "上一课：" + prev.title : "";
    prevBtn.onclick = () => { if (prev) selectLesson(prev, { scroll: false }); };

    nextBtn.disabled = !next;
    nextBtn.textContent = next ? "下一课 →" : "本组已学完";
    nextBtn.title = next ? "下一课：" + next.title : "";
    nextBtn.onclick = () => { if (next) selectLesson(next, { scroll: false }); };
  }

  function updateProgressUI() {
    const total = allLessons.length;
    const doneAll = allLessons.filter(l => progress.completed.has(l.id)).length;
    byId("overall-progress").textContent = "已学 " + doneAll + " / " + total + " 课";

    const scope = getScopeLessons();
    const doneScope = scope.filter(l => progress.completed.has(l.id)).length;
    const pct = scope.length ? Math.round((doneScope / scope.length) * 100) : 0;
    byId("catalog-stats").textContent = "显示 " + visibleLessons.length + " 课 · 已学 " + doneScope + "/" + scope.length;
    byId("progress-fill").style.width = pct + "%";

    if (current) {
      const isDone = progress.completed.has(current.id);
      doneBtn.setAttribute("aria-pressed", String(isDone));
      doneBtn.textContent = isDone ? "✓ 已学完" : "标记已学";
    }
    renderPaths();
  }

  function updatePathUI() {
    const banner = byId("path-banner");
    if (activePathId && pathById.has(activePathId)) {
      const path = pathById.get(activePathId);
      const seq = path.lessons.map(id => lessonById.get(id)).filter(Boolean);
      const pos = current ? seq.findIndex(l => l.id === current.id) : -1;
      const stepTxt = pos >= 0 ? "（第 " + (pos + 1) + " / " + seq.length + " 课）" : "（共 " + seq.length + " 课）";
      byId("path-banner-text").textContent = "正在按「" + path.audience + "」岗位路径学习 " + stepTxt;
      banner.hidden = false;
    } else {
      banner.hidden = true;
    }
    updateNavButtons();
    renderPaths();
  }

  function renderCatalog() {
    const q = searchInput.value.trim().toLowerCase();
    const role = roleSelect.value;
    const type = typeSelect.value;
    const scope = q ? allLessons : getScopeLessons();
    const pathFilter = activePathId && pathById.has(activePathId) ? new Set(pathById.get(activePathId).lessons) : null;

    visibleLessons = [];
    const groups = new Map();
    const showProductTag = registry.products.length > 1 && (selectedProduct === "all" || selectedProduct === "overview" || Boolean(q));

    for (const lesson of scope) {
      if (pathFilter && !pathFilter.has(lesson.id)) continue;
      if (role && !lesson.roles.includes(role)) continue;
      if (type && lesson.type !== type) continue;
      if (q) {
        const hay = [
          lesson.id, lesson.alias, lesson.title, lesson.details,
          lesson.featureGroup, lesson.productName,
          ...lesson.chapters.map(c => c[1])
        ].join(" ").toLowerCase();
        if (!hay.includes(q)) continue;
      }
      visibleLessons.push(lesson);

      const groupKey = showProductTag ? lesson.productName + " · " + lesson.featureGroup : lesson.featureGroup;
      if (!groups.has(groupKey)) {
        const wrap = make("div", "", "lesson-group");
        wrap.append(make("h4", groupKey));
        groups.set(groupKey, wrap);
      }

      const isDone = progress.completed.has(lesson.id);
      const link = make("a", "", "lesson" + (isDone ? " is-done" : ""));
      link.href = "#" + lesson.id;
      if (current && current.id === lesson.id) link.setAttribute("aria-current", "true");

      const status = make("span", isDone ? "✓" : "", "lesson-status");
      status.setAttribute("aria-hidden", "true");
      const title = make("strong", lesson.title);
      const time = make("time", lesson.duration);

      const sub = make("div", "", "lesson-sub");
      const pill = make("span", lesson.overview ? "全景导览" : registry.types[lesson.type], "mini-pill" + (lesson.overview ? " overview" : ""));
      sub.append(pill);
      if (showProductTag) sub.append(make("span", lesson.productName, "mini-pill product"));
      sub.append(document.createTextNode(lesson.id));

      link.append(status, makeThumb(lesson, "lesson-thumb", 66, 37), title, time, sub);
      groups.get(groupKey).append(link);
    }

    byId("lessons").replaceChildren(...groups.values());
    byId("empty").hidden = visibleLessons.length !== 0;
    resetBtn.hidden = !(q || role || type || activePathId);
    updateProgressUI();
    updateNavButtons();
  }

  function highlightActiveChapter(timeSec) {
    if (!current || !chapterButtons.length) return;
    let activeIdx = 0;
    for (let i = 0; i < current.chapters.length; i++) {
      if (timeSec + 0.35 >= current.chapters[i][0]) activeIdx = i;
      else break;
    }
    chapterButtons.forEach((btn, idx) => {
      if (idx === activeIdx) btn.setAttribute("aria-current", "step");
      else btn.removeAttribute("aria-current");
    });
  }

  function selectLesson(lesson, opts = {}) {
    if (!lesson) return;
    const isSame = current && current.id === lesson.id;
    current = lesson;
    progress.lastLesson = lesson.id;
    saveState();

    if (!isSame) {
      const assets = registry.resolveLessonMedia(lesson);

      byId("media-error").hidden = true;
      byId("seek-error").hidden = true;
      video.poster = assets.poster;
      video.src = assets.video;
      applySpeed(savedSpeed);
      resetControlsForLesson(lesson);
      lastSavedSec = 0;

      const savedPos = progress.positions[lesson.id];
      if (typeof savedPos === "number" && savedPos > 3 && savedPos < (lesson.seconds || 9999) - 5) {
        video.addEventListener("loadedmetadata", () => {
          try { video.currentTime = savedPos; } catch (_) {}
        }, { once: true });
      }

      byId("open-media").href = assets.video;
      byId("open-srt").href = assets.subtitle;
      byId("lesson-id").textContent = lesson.id;
      const typeEl = byId("lesson-type");
      typeEl.textContent = lesson.overview ? "全景导览 · " + registry.types[lesson.type] : registry.types[lesson.type];
      typeEl.className = "type-badge" + (lesson.overview ? " overview" : "");
      byId("lesson-duration").textContent = lesson.duration;
      byId("lesson-title").textContent = lesson.title;
      byId("lesson-detail").textContent = lesson.details;
      byId("chapters-count").textContent = "（" + lesson.chapters.length + " 节）";

      chapterButtons = [];
      const items = lesson.chapters.map(([sec, label]) => {
        const li = make("li");
        const btn = make("button");
        btn.type = "button";
        btn.append(make("span", fmtClock(sec), "chap-time"), document.createTextNode(label));
        btn.addEventListener("click", () => {
          if (!video.readyState) {
            byId("seek-error").hidden = false;
            return;
          }
          byId("seek-error").hidden = true;
          video.currentTime = sec;
          highlightActiveChapter(sec);
          video.play().catch(() => {});
        });
        chapterButtons.push(btn);
        li.append(btn);
        return li;
      });
      byId("chapters").replaceChildren(...items);
      highlightActiveChapter(savedPos || 0);
    }

    if (location.hash !== "#" + lesson.id) {
      history.replaceState(null, "", "#" + lesson.id);
    }
    if (opts.scroll) {
      byId("player").scrollIntoView({ behavior: "smooth", block: "start" });
    }
    renderCatalog();
    updatePathUI();
  }

  function startPath(pathId, firstLessonId) {
    const path = pathById.get(pathId);
    if (!path) return;
    activePathId = pathId;
    if (registry.products.length > 1) selectedProduct = "all";
    searchInput.value = "";
    roleSelect.value = "";
    typeSelect.value = "";
    renderProductTabs();
    populateFilters();

    const seq = path.lessons.map(id => lessonById.get(id)).filter(Boolean);
    const target = firstLessonId
      ? lessonById.get(firstLessonId)
      : (seq.find(l => !progress.completed.has(l.id)) || seq[0]);
    selectLesson(target, { scroll: true });
  }

  function renderPaths() {
    const container = byId("path-content");
    container.innerHTML = "";
    for (const path of registry.paths) {
      const lessons = path.lessons.map(id => lessonById.get(id)).filter(Boolean);
      if (!lessons.length) continue;
      const totalSec = lessons.reduce((s, l) => s + (l.seconds || 0), 0);
      const doneCount = lessons.filter(l => progress.completed.has(l.id)).length;
      const pct = lessons.length ? Math.round((doneCount / lessons.length) * 100) : 0;

      const card = make("article", "", "path-card" + (activePathId === path.id ? " is-active" : "") + (path.recommended ? " is-recommended" : ""));
      const head = make("div", "", "path-card-head");
      const icon = make("span", "", "path-icon");
      icon.setAttribute("aria-hidden", "true");
      icon.innerHTML = PATH_ICONS[path.id] || ICONS.pathDefault;
      const titleBox = make("div", "", "path-title");
      const h3 = make("h3");
      h3.append(document.createTextNode(path.audience));
      if (path.recommended) h3.append(make("span", "推荐", "path-badge"));
      titleBox.append(h3, make("span", path.role, "path-role"));
      const meta = make("span", lessons.length + " 课 · 约 " + fmtMins(totalSec) + " 分钟", "path-meta");
      head.append(icon, titleBox, meta);

      const progRow = make("div", "", "path-progress-row");
      const bar = make("div", "", "path-progress");
      bar.setAttribute("role", "img");
      bar.setAttribute("aria-label", "已学 " + doneCount + " / " + lessons.length + " 课");
      const barFill = make("span", "", "path-progress-fill");
      barFill.style.width = pct + "%";
      bar.append(barFill);
      progRow.append(bar, make("span", "已学 " + doneCount + " / " + lessons.length, "path-prog"));

      const ol = make("ol", "", "path-list");
      lessons.forEach((l, idx) => {
        const done = progress.completed.has(l.id);
        const li = make("li", "", done ? "is-done" : "");
        const step = make("span", done ? "✓" : String(idx + 1), "path-step");
        step.setAttribute("aria-hidden", "true");
        const a = make("a", l.title);
        a.href = "#" + l.id;
        a.addEventListener("click", ev => {
          ev.preventDefault();
          startPath(path.id, l.id);
        });
        li.append(step, makeThumb(l, "path-thumb", 44, 25), a);
        ol.append(li);
      });

      const foot = make("div", "", "path-foot");
      const btn = make("button", activePathId === path.id ? "学习中" : (doneCount > 0 && doneCount < lessons.length ? "继续路径" : "按此路径学习"), "btn-path");
      btn.type = "button";
      btn.addEventListener("click", () => startPath(path.id));
      foot.append(btn);

      card.append(head, progRow, ol, foot);
      container.append(card);
    }
  }

  function navigateFromHash() {
    const key = decodeURIComponent(location.hash.slice(1));
    const lesson = lessonById.get(key) || allLessons.find(l => l.alias === key);
    if (lesson) {
      selectLesson(lesson, { scroll: Boolean(current) });
    } else if (!current) {
      const initial = (progress.lastLesson && lessonById.get(progress.lastLesson)) || allLessons[0];
      selectLesson(initial, { scroll: false });
    }
  }

  // Events
  video.addEventListener("error", () => { byId("media-error").hidden = false; });
  video.addEventListener("timeupdate", () => {
    if (!current) return;
    const t = video.currentTime;
    highlightActiveChapter(t);
    if (Math.abs(t - lastSavedSec) >= 5) {
      lastSavedSec = t;
      progress.positions[current.id] = Math.floor(t);
      saveState();
    }
    if (video.duration > 10 && t / video.duration >= 0.9 && !progress.completed.has(current.id)) {
      progress.completed.add(current.id);
      saveState();
      renderCatalog();
    }
  });
  video.addEventListener("ended", () => {
    if (!current) return;
    progress.completed.add(current.id);
    delete progress.positions[current.id];
    saveState();
    renderCatalog();
  });

  doneBtn.addEventListener("click", () => {
    if (!current) return;
    if (progress.completed.has(current.id)) progress.completed.delete(current.id);
    else progress.completed.add(current.id);
    saveState();
    renderCatalog();
  });

  roleSelect.addEventListener("change", renderCatalog);
  typeSelect.addEventListener("change", renderCatalog);
  searchInput.addEventListener("input", renderCatalog);
  resetBtn.addEventListener("click", () => {
    searchInput.value = "";
    roleSelect.value = "";
    typeSelect.value = "";
    activePathId = null;
    renderCatalog();
    updatePathUI();
  });
  byId("exit-path").addEventListener("click", () => {
    activePathId = null;
    renderCatalog();
    updatePathUI();
  });
  window.addEventListener("hashchange", navigateFromHash);

  // Boot
  renderProductTabs();
  populateFilters();
  renderPaths();
  navigateFromHash();
})();
