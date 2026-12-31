"use strict";

const byId = id => document.getElementById(id);
const make = (tag, label) => {
  const element = document.createElement(tag);
  if (label) element.textContent = label;
  return element;
};
const lessonById = new Map(academy.lessons.map(lesson => [lesson.id, lesson]));
const linkTo = (id, label = id) => {
  const link = make("a", label);
  link.href = "#" + id;
  return link;
};
const timeLabel = seconds => {
  const whole = Math.round(seconds);
  return [Math.floor(whole / 60), whole % 60].map(part => String(part).padStart(2, "0")).join(":");
};

const video = byId("media");
const roles = byId("role");
const types = byId("type");
let current;
let visibleLinks;

for (const role of new Set(academy.lessons.flatMap(lesson => lesson.roles))) {
  roles.add(new Option(role, role));
}
for (const key of new Set(academy.lessons.map(lesson => lesson.type))) {
  types.add(new Option(academy.types[key], key));
}
video.addEventListener("error", () => { byId("media-error").hidden = false; });

function markCurrent() {
  for (const link of visibleLinks) {
    if (link.hash === "#" + current?.id) link.setAttribute("aria-current", "true");
    else link.removeAttribute("aria-current");
  }
}

function filterLessons() {
  visibleLinks = [];
  const groups = new Map();
  for (const lesson of academy.lessons) {
    if (roles.value && !lesson.roles.includes(roles.value)) continue;
    if (types.value && lesson.type !== types.value) continue;
    const link = linkTo(lesson.id);
    link.className = "lesson";
    link.replaceChildren(
      make("strong", lesson.title),
      make("time", lesson.duration),
      make("small", lesson.id + " · " + academy.types[lesson.type])
    );
    if (!groups.has(lesson.featureGroup)) {
      const group = make("div");
      group.className = "lesson-group";
      group.append(make("h4", lesson.featureGroup));
      groups.set(lesson.featureGroup, group);
    }
    groups.get(lesson.featureGroup).append(link);
    visibleLinks.push(link);
  }
  byId("lessons").replaceChildren(...groups.values());
  byId("empty").hidden = visibleLinks.length !== 0;
  markCurrent();
}

function showLesson(lesson) {
  if (lesson === current) return;
  current = lesson;
  const module = academy.modules[lesson.group];
  const folder = lesson.reviewFolder || module.reviewFolder;
  const base = new URL(encodeURIComponent(folder) + "/" + lesson.id + "/", academy.mediaRoot);
  const media = new URL(lesson.id + ".mp4", base);
  const subtitle = new URL(lesson.id + ".srt", base);
  const poster = new URL("封面.jpg", base);
  byId("media-error").hidden = true;
  byId("seek-error").hidden = true;
  video.poster = poster.href;
  video.src = media.href;
  byId("open-media").href = media.href;
  byId("open-srt").href = subtitle.href;
  byId("lesson-meta").textContent = [lesson.id, academy.types[lesson.type], lesson.duration].join(" ／ ");
  byId("lesson-title").textContent = lesson.title;
  byId("lesson-detail").textContent = lesson.details;

  const chapters = lesson.chapters.map(([seconds, step]) => {
    const item = make("li");
    const button = make("button", timeLabel(seconds) + "  " + step);
    button.type = "button";
    button.addEventListener("click", () => {
      if (!video.readyState) {
        byId("seek-error").hidden = false;
        return;
      }
      byId("seek-error").hidden = true;
      video.currentTime = seconds;
      video.play().catch(() => {});
    });
    item.append(button);
    return item;
  });
  byId("chapters").replaceChildren(...chapters);
  markCurrent();
}

function navigate() {
  const key = location.hash.slice(1);
  const lesson = lessonById.get(key) || academy.lessons.find(item => item.alias === key);
  if (lesson) {
    showLesson(lesson);
    byId("player").scrollIntoView({ block: "start" });
  } else if (!current) {
    showLesson(academy.lessons[0]);
  }
}

function renderPaths() {
  for (const path of academy.paths) {
    const group = make("article");
    const list = make("ol");
    for (const id of path.lessons) {
      const item = make("li");
      item.append(linkTo(id, lessonById.get(id).title));
      list.append(item);
    }
    group.append(make("h3", path.audience), make("small", path.role), list);
    byId("path-content").append(group);
  }
}

filterLessons();
renderPaths();
navigate();
roles.addEventListener("change", filterLessons);
types.addEventListener("change", filterLessons);
window.addEventListener("hashchange", navigate);
