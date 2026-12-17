const search = document.querySelector("#q");
const categories = document.querySelector("#categories");
const tagToggle = document.querySelector("#tag-toggle");
const tagFilter = document.querySelector("#tag-filter");
const tagSearch = tagFilter.querySelector("input");
const tags = document.querySelector("#tags");
const sort = document.querySelector("#sort");
const archived = document.querySelector("#archived");
const clear = document.querySelector("#clear");
const empty = document.querySelector("#empty");
const status = document.querySelector("#status");
const results = document.querySelector("#results");
const preview = document.querySelector("#preview");
const collator = new Intl.Collator("en", { sensitivity: "base", numeric: true });
const numberFormat = new Intl.NumberFormat("en");

function element(type, className, text) {
  const node = document.createElement(type);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

document.addEventListener("keydown", event => {
  if (event.key !== "/" || event.metaKey || event.ctrlKey || event.altKey ||
      event.target.matches("input, select, textarea") || preview.open) return;
  event.preventDefault();
  tagFilter.hidePopover();
  search.focus();
});

function positionTags() {
  const rect = tagToggle.getBoundingClientRect();
  const below = innerHeight - rect.bottom >= rect.top;
  tagFilter.style.left = `${rect.left}px`;
  tagFilter.style.top = below ? `${rect.bottom + 6}px` : "auto";
  tagFilter.style.bottom = below ? "auto" : `${innerHeight - rect.top + 6}px`;
  tagFilter.style.maxHeight = `${Math.min(440, (below ? innerHeight - rect.bottom : rect.top) - 16)}px`;
}

tagFilter.addEventListener("toggle", event => {
  if (event.newState === "open") {
    positionTags();
    window.addEventListener("resize", positionTags);
    window.addEventListener("scroll", positionTags, { passive: true });
  } else {
    window.removeEventListener("resize", positionTags);
    window.removeEventListener("scroll", positionTags);
  }
});

function commitAge(days) {
  if (days <= 0) return "Today";
  if (days === 1) return "Yesterday";
  if (days < 7) return `${days}d ago`;
  if (days < 30) return `${Math.floor(days / 7)}w ago`;
  if (days < 365) return `${Math.floor(days / 30)}mo ago`;
  return `${Math.floor(days / 365)}y ago`;
}

function activity(project, today = new Date()) {
  if (project.archived) return element("span", "activity archived", "Archived");
  const date = new Date(Date.parse(project.last_commit_at));
  if (!Number.isFinite(date.getTime())) return null;

  const day = d => Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86_400_000;
  const days = day(today) - day(date);
  const months = (today.getFullYear() - date.getFullYear()) * 12 + today.getMonth() - date.getMonth();
  const recent = months < 6 || (months === 6 && date.getDate() >= today.getDate());
  const level = days <= 30 ? "active" : recent ? "quiet" : "dormant";
  const label = element("span", `activity ${level}`, commitAge(days));
  label.title = `Last commit: ${date.toLocaleDateString()}`;
  label.ariaLabel = label.title;
  return label;
}

function starCount(project) {
  if (!Number.isInteger(project.stars)) return null;
  const count = numberFormat.format(project.stars);
  const label = element("span", "stars", count);
  label.title = `${count} GitHub stars`;
  label.ariaLabel = label.title;
  return label;
}

function projectLink(url, label, showLabel) {
  const anchor = element("a", "project-link");
  anchor.href = url;
  anchor.title = url;
  anchor.ariaLabel = label;
  const icon = element("span", `link-icon ${label.toLowerCase()}`);
  icon.ariaHidden = "true";
  anchor.append(icon);
  if (showLabel) anchor.append(label);
  return anchor;
}

const hosts = new Map([
  ["github.com", "GitHub"],
  ["gitlab.com", "GitLab"],
  ["tangled.org", "Tangled"],
]);

function projectLinks(project, showLabels = false) {
  const links = [];
  if (project.repo_url) {
    const host = new URL(project.repo_url).hostname.replace(/^www\./, "");
    links.push(projectLink(project.repo_url, hosts.get(host) ?? "Repository", showLabels));
  }
  if (project.website_url) {
    links.push(projectLink(project.website_url, "Website", showLabels || !project.repo_url));
  }
  return links;
}

function image(url, className, lazy) {
  const img = element("img", className);
  img.alt = "";
  img.referrerPolicy = "no-referrer";
  img.loading = lazy ? "lazy" : "eager";
  img.decoding = "async";
  img.src = url;
  return img;
}

function projectIcon(project, lazy = true) {
  const initial = project.name.trim()[0].toUpperCase();
  const icon = element("span", "icon", initial);
  icon.ariaHidden = "true";
  if (project.icon && project.icon !== project.screenshot) {
    const img = image(project.icon, "", lazy);
    img.addEventListener("error", () => { icon.textContent = initial; }, { once: true });
    icon.replaceChildren(img);
  }
  return icon;
}

// The same artwork frames the thumbnail and the dialog. Reserve its size even
// while an image is loading or when a remote screenshot is unavailable.
function artwork(project, large = false) {
  const media = element(large ? "div" : "button", "media");
  const hues = [225, 12, 185, 269, 150, 30, 337, 201, 258];
  let hash = 0;
  for (const char of project.name) hash = (hash * 31 + char.codePointAt(0)) >>> 0;
  media.style.setProperty("--hue", hues[hash % hues.length]);
  if (!large) media.append(projectIcon(project));

  function cover() {
    media.classList.add("cover");
    media.append(element("span", "cover-name", project.name));
  }
  if (!project.screenshot) {
    cover();
  } else {
    const img = image(project.screenshot, "screenshot", !large);
    const visual = large ? element("a", "original") : media;
    if (large) {
      visual.href = project.screenshot;
      visual.target = "_blank";
      visual.rel = "noopener noreferrer";
      visual.ariaLabel = `Open full-size ${project.name} screenshot in a new tab`;
      visual.title = "Open full-size screenshot ↗";
      media.append(visual);
    }
    img.addEventListener("error", () => {
      (large ? visual : img).remove();
      cover();
    }, { once: true });
    visual.append(img);
  }
  return media;
}

function classification(project, selectTag) {
  const label = element("span", "category", project.category);
  for (const tag of project.tags ?? []) {
    const entry = element("span", "tag-entry");
    const item = element(selectTag ? "button" : "span", "tag", tag);
    if (selectTag) item.addEventListener("click", () => selectTag(tag));
    entry.append(item);
    label.append(entry);
  }
  return label;
}

function showPreview(project) {
  const media = artwork(project, true);
  media.id = "preview-media";
  preview.querySelector("#preview-media").replaceWith(media);
  const identity = preview.querySelector(".identity");
  identity.querySelector(".icon")?.remove();
  identity.prepend(projectIcon(project, false));
  preview.querySelector("h2").textContent = project.name;
  preview.querySelector(".category").replaceWith(classification(project));
  preview.querySelector(".metadata").replaceChildren(...[starCount(project), activity(project)].filter(Boolean));
  preview.querySelector(".description").textContent = project.description;
  preview.querySelector(".project-links").replaceChildren(...projectLinks(project, true));
  preview.showModal();
  preview.scrollTop = 0;
}

preview.addEventListener("click", event => {
  if (event.target === preview) preview.close();
});

function card(project, selectTag) {
  const article = element("article", "card");
  const button = artwork(project);
  button.ariaLabel = `Preview ${project.name}`;
  button.setAttribute("aria-haspopup", "dialog");
  button.addEventListener("click", () => showPreview(project));

  const identity = element("div", "identity");
  const heading = element("h2");
  const name = element("a", "", project.name);
  name.href = project.repo_url ?? project.website_url;
  heading.append(name);
  const links = element("div", "project-links");
  links.append(...projectLinks(project));
  identity.append(heading, links);
  const count = starCount(project);
  if (count) identity.append(count);
  const facts = element("div", "facts");
  facts.append(classification(project, selectTag));
  const lastCommit = activity(project);
  if (lastCommit) facts.append(lastCommit);
  article.append(button, identity, element("p", "excerpt", project.description), facts);
  return article;
}

async function start() {
  const response = await fetch("./catalog.json", { cache: "no-cache" });
  if (!response.ok) throw new Error(`Catalog request failed: ${response.status}`);
  const catalog = await response.json();
  const { projects } = catalog;
  const hasStars = projects.some(project => Number.isInteger(project.stars));
  const defaultCategory = catalog.categories.includes("Apps") ? "Apps" : "";
  let category = defaultCategory;
  let selectedTag = "";
  const categoryButtons = new Map();
  const tagButtons = new Map();

  function option(name, label, parent, select) {
    const button = element("button", "", label);
    button.value = name;
    button.append(element("span", "count"));
    button.addEventListener("click", () => select(name));
    parent.append(button);
    return button;
  }

  for (const name of ["", ...catalog.categories]) {
    categoryButtons.set(name, option(name, name || "All", categories, value => {
      category = value;
      update();
    }));
  }
  function selectTag(name) {
    selectedTag = selectedTag === name ? "" : name;
    tagFilter.hidePopover();
    update();
    tagToggle.focus({ preventScroll: true });
  }
  const tagNames = [...new Set(projects.flatMap(p => p.tags ?? []))].sort(collator.compare);
  for (const name of ["", ...tagNames]) {
    tagButtons.set(name, option(name, name || "Any tag", tags, selectTag));
  }
  function findTags() {
    const term = tagSearch.value.trim().toLowerCase();
    for (const [name, button] of tagButtons) button.hidden = !name.toLowerCase().includes(term);
    tagFilter.querySelector("p").hidden = !!tags.querySelector("button:not([hidden])");
  }
  tagSearch.addEventListener("input", findTags);
  tagSearch.addEventListener("keydown", event => {
    if (event.key === "Enter") tags.querySelector("button:not([hidden])")?.click();
  });
  tagFilter.addEventListener("beforetoggle", event => {
    if (event.newState !== "open") return;
    tagSearch.value = "";
    findTags();
  });

  const byName = projects.toSorted((a, b) => collator.compare(a.name, b.name));
  // Stable sort keeps equal star counts in name order.
  const byStars = byName.toSorted((a, b) => (b.stars ?? -1) - (a.stars ?? -1));
  const cards = new Map();

  function renderCards(matches) {
    const order = sort.value === "stars" ? byStars : byName;
    let next = results.firstElementChild;
    for (const project of order) {
      const hidden = !matches.has(project);
      let article = cards.get(project);
      if (!article) {
        if (hidden) continue;
        article = card(project, selectTag);
        cards.set(project, article);
      }
      if (article.hidden !== hidden) article.hidden = hidden;

      // Leave cards in place unless they're new or the sort order changed.
      if (article === next) next = next.nextElementSibling;
      else results.insertBefore(article, next);
    }
  }

  let searchFrame;
  let searchTimer;
  function cancelPendingSearch() {
    cancelAnimationFrame(searchFrame);
    clearTimeout(searchTimer);
  }

  function render() {
    cancelPendingSearch();
    tagToggle.hidden = !tagNames.length || (category !== "" && category !== "Apps");
    if (tagToggle.hidden) selectedTag = "";
    const words = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const candidates = projects.filter(project => {
      if (!archived.checked && project.archived) return false;
      const text = `${project.name} ${project.description}`.toLowerCase();
      return words.every(word => text.includes(word));
    });
    const inCategory = candidates.filter(project => !category || project.category === category);
    for (const [name, button] of categoryButtons) {
      button.ariaPressed = String(name === category);
      button.lastChild.textContent = name ? candidates.filter(p => p.category === name).length : candidates.length;
    }
    const tagCounts = new Map();
    for (const project of inCategory) {
      for (const tag of project.tags ?? []) tagCounts.set(tag, (tagCounts.get(tag) ?? 0) + 1);
    }
    for (const [name, button] of tagButtons) {
      button.ariaPressed = String(name === selectedTag);
      button.lastChild.textContent = name ? tagCounts.get(name) ?? 0 : inCategory.length;
    }
    tagToggle.querySelector("span").textContent = selectedTag || "App tags";
    tagToggle.classList.toggle("selected", !!selectedTag);
    sort.parentElement.querySelector("span").textContent = `Sort: ${sort.selectedOptions[0].text}`;
    clear.hidden = !(archived.checked || selectedTag || search.value);
    document.querySelector("#star-note").hidden = sort.value !== "stars" || hasStars;

    const matches = new Set(selectedTag ? inCategory.filter(p => p.tags?.includes(selectedTag)) : inCategory);
    renderCards(matches);
    empty.hidden = matches.size !== 0;
    status.textContent = `${matches.size} of ${projects.length} projects`;
  }

  function restore() {
    const params = new URLSearchParams(location.search);
    category = categoryButtons.has(params.get("category")) ? params.get("category") : defaultCategory;
    selectedTag = tagButtons.has(params.get("tag")) ? params.get("tag") : "";
    search.value = params.get("q") ?? "";
    sort.value = params.get("sort") === "az" ? "az" : "stars";
    archived.checked = params.get("archived") === "1";
    render();
  }

  function update() {
    render();
    const url = new URL(location.href);
    url.searchParams.delete("view");
    url.searchParams.delete("type");
    const filters = {
      category: category === defaultCategory ? null : category,
      tag: selectedTag || null,
      q: search.value || null,
      sort: sort.value === "stars" ? null : sort.value,
      archived: archived.checked ? "1" : null,
    };
    for (const [key, value] of Object.entries(filters)) {
      if (value === null) url.searchParams.delete(key);
      else url.searchParams.set(key, value);
    }
    history.replaceState(null, "", url);
    window.scrollTo(0, 0);
  }
  function reset() {
    search.value = selectedTag = "";
    archived.checked = false;
    update();
    categoryButtons.get(category).focus();
  }
  clear.addEventListener("click", reset);
  empty.querySelector("button").addEventListener("click", reset);
  search.addEventListener("input", () => {
    cancelPendingSearch();
    // Animation callbacks run before paint. Queue the grid update as a separate
    // task so the browser can paint the typed character first.
    searchFrame = requestAnimationFrame(() => {
      searchTimer = setTimeout(update, 0);
    });
  });
  for (const field of [sort, archived]) field.addEventListener("input", update);
  window.addEventListener("popstate", restore);
  restore();
}

start().catch(error => {
  status.textContent = "Could not load the catalog. Build it and serve the dist directory over HTTP.";
  console.error(error);
});
