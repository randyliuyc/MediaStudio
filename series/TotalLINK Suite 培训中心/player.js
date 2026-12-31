"use strict";

(function () {
  const registry = window.academyRegistry;
  if (!registry || !registry.products.length) return;

  const params = new URLSearchParams(location.search);
  if (params.get("embed") === "1") {
    document.documentElement.classList.add("embed-mode");
  }

  const STORAGE_KEY = "totallink_academy_progress_v1";
  const byId = id => document.getElementById(id);
  const make = (tag, text, className) => {
    const el = document.createElement(tag);
    if (text) el.textContent = text;
    if (className) el.className = className;
    return el;
  };
  const fmtClock = seconds => {
    const whole = Math.round(seconds);
    return [Math.floor(whole / 60), whole % 60].map(n => String(n).padStart(2, "0")).join(":");
  };
  const fmtMins = seconds => Math.max(1, Math.round(seconds / 60));

  // Flatten all registered products into unified lesson catalog
  const allLessons = [];
  const productById = new Map();
  for (const product of registry.products) {
    productById.set(product.id, product);
    for (const lesson of product.lessons) {
      allLessons.push(Object.assign({}, lesson, {
        productId: product.id,
        productCode: product.code,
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

  if (window.innerWidth <= 860) {
    byId("chapters-box").open = false;
  }

  function getScopeLessons() {
    if (selectedProduct === "all") return allLessons;
    if (selectedProduct === "overview") return allLessons.filter(l => l.overview);
    return allLessons.filter(l => l.productId === selectedProduct);
  }

  function renderProductTabs() {
    const container = byId("product-tabs");
    container.innerHTML = "";
    const tabs = [];
    if (registry.products.length > 1) {
      tabs.push({ id: "all", label: "全部模块", count: allLessons.length });
      const overviews = allLessons.filter(l => l.overview);
      if (overviews.length) {
        tabs.push({ id: "overview", label: "售前全景导览", count: overviews.length });
      }
    }
    for (const p of registry.products) {
      tabs.push({ id: p.id, label: p.name, count: p.lessons.length });
    }
    for (const t of tabs) {
      const btn = make("button", "", "product-tab");
      btn.type = "button";
      btn.role = "tab";
      btn.setAttribute("aria-selected", String(t.id === selectedProduct));
      btn.append(document.createTextNode(t.label), make("span", t.count + " 课", "tab-count"));
      btn.addEventListener("click", () => {
        selectedProduct = t.id;
        activePathId = null;
        renderProductTabs();
        populateFilters();
        renderCatalog();
        updatePathUI();
      });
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

      link.append(status, title, time, sub);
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
      const base = new URL(encodeURIComponent(lesson.reviewFolder) + "/" + lesson.id + "/", registry.mediaRoot);
      const media = new URL(lesson.id + ".mp4", base);
      const subtitle = new URL(lesson.id + ".srt", base);
      const poster = new URL("封面.jpg", base);

      byId("media-error").hidden = true;
      byId("seek-error").hidden = true;
      video.poster = poster.href;
      video.src = media.href;
      lastSavedSec = 0;

      const savedPos = progress.positions[lesson.id];
      if (typeof savedPos === "number" && savedPos > 3 && savedPos < (lesson.seconds || 9999) - 5) {
        video.addEventListener("loadedmetadata", () => {
          try { video.currentTime = savedPos; } catch (_) {}
        }, { once: true });
      }

      byId("open-media").href = media.href;
      byId("open-srt").href = subtitle.href;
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

      const card = make("article", "", "path-card" + (activePathId === path.id ? " is-active" : ""));
      const head = make("div", "", "path-card-head");
      const titleBox = make("div");
      titleBox.append(make("h3", path.audience), make("span", path.role, "path-role"));
      const meta = make("span", lessons.length + " 课 · 约 " + fmtMins(totalSec) + " 分钟", "path-meta");
      head.append(titleBox, meta);

      const ol = make("ol", "", "path-list");
      for (const l of lessons) {
        const li = make("li", "", progress.completed.has(l.id) ? "is-done" : "");
        const a = make("a", (progress.completed.has(l.id) ? "✓ " : "") + l.title);
        a.href = "#" + l.id;
        a.addEventListener("click", ev => {
          ev.preventDefault();
          startPath(path.id, l.id);
        });
        li.append(a);
        ol.append(li);
      }

      const foot = make("div", "", "path-foot");
      foot.append(make("span", "已学 " + doneCount + " / " + lessons.length, "path-prog"));
      const btn = make("button", activePathId === path.id ? "学习中" : (doneCount > 0 && doneCount < lessons.length ? "继续路径" : "按此路径学习"), "btn-path");
      btn.type = "button";
      btn.addEventListener("click", () => startPath(path.id));
      foot.append(btn);

      card.append(head, ol, foot);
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
