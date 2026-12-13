const form = document.querySelector("#filters");
const fields = [...form.querySelectorAll("input, select")];
const [search, category, sort, includeArchived] = fields;
const tagFilter = document.querySelector("#tag-filter");
const tagToggle = document.querySelector("#tag-toggle");
const tags = document.querySelector("#tags");
tagToggle.addEventListener("click", () => {
  tagToggle.ariaExpanded = String(tagToggle.ariaExpanded !== "true");
});
const preview = document.querySelector("#preview");
preview.addEventListener("click", event => {
  if (event.target === preview) preview.close();
});
const status = document.querySelector("#status");
const results = document.querySelector("#results");
const starNote = document.querySelector("#star-note");
const collator = new Intl.Collator("en", { sensitivity: "base", numeric: true });
const numberFormat = new Intl.NumberFormat("en");
const relativeTime = new Intl.RelativeTimeFormat("en");

function activityStatus(project, today = new Date()) {
  if (project.archived) return { status: "archived", label: "Repository archived" };
  const date = new Date(Date.parse(project.last_commit_at));
  if (!Number.isFinite(date.getTime())) return null;

  const day = d => Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86_400_000;
  const days = day(today) - day(date);
  const months = (today.getFullYear() - date.getFullYear()) * 12 + today.getMonth() - date.getMonth();
  const withinSixMonths = months < 6 || (months === 6 && date.getDate() >= today.getDate());
  const status = days <= 30 ? "active" : withinSixMonths ? "quiet" : "dormant";
  return { status, label: `Last commit ${commitAge(days)}` };
}

function commitAge(days) {
  if (days <= 0) return "today";
  if (days === 1) return "yesterday";
  if (days < 7) return relativeTime.format(-days, "day");
  if (days < 30) return relativeTime.format(-Math.floor(days / 7), "week");
  if (days < 365) return relativeTime.format(-Math.floor(days / 30), "month");
  return relativeTime.format(-Math.floor(days / 365), "year");
}

function element(type, className, text) {
  const node = document.createElement(type);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

const linkIcons = {
  Repository: "m9 6-6 6 6 6m6-12 6 6-6 6",
  Website: "M22 12a10 10 0 1 0-20 0 10 10 0 0 0 20 0ZM2 12h20M12 2c5 5 5 15 0 20-5-5-5-15 0-20Z",
};

function projectLink(url, label) {
  const anchor = element("a", "project-link");
  anchor.href = url;
  anchor.title = url;
  anchor.setAttribute("aria-label", label);
  if (label === "GitHub" || label === "GitLab") {
    const icon = element("span", `brand-icon ${label.toLowerCase()}`);
    icon.setAttribute("aria-hidden", "true");
    anchor.append(icon);
    return anchor;
  }
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS(ns, "path");
  path.setAttribute("d", linkIcons[label]);
  path.setAttribute("fill", "none");
  path.setAttribute("stroke", "currentColor");
  path.setAttribute("stroke-width", "1.7");
  svg.append(path);
  anchor.append(svg);
  return anchor;
}

function card(project) {
  const article = element("article", "card");
  const identity = element("div", "identity");
  const initial = project.name.trim().slice(0, 1).toUpperCase();
  const icon = element("span", "icon", initial);
  icon.setAttribute("aria-hidden", "true");
  if (project.icon && project.icon !== project.screenshot) {
    const img = element("img");
    img.alt = "";
    img.loading = "lazy";
    img.referrerPolicy = "no-referrer";
    img.addEventListener("error", () => { icon.textContent = initial; }, { once: true });
    img.src = project.icon;
    icon.replaceChildren(img);
  }
  const heading = element("h2");
  const link = element("a", "", project.name);
  link.href = project.repo_url ?? project.website_url;
  heading.append(link);
  const title = element("div");
  const categoryLabel = element("div", "category");
  categoryLabel.append(element("b", "", project.category));
  if (project.tags?.length) {
    const sortedTags = [...project.tags].sort(collator.compare);
    categoryLabel.append(" / ", sortedTags.join(" · "));
  }
  const footer = element("div", "metadata");
  const activity = activityStatus(project);
  if (activity) {
    const dot = element("span", `activity-dot ${activity.status}`);
    dot.dataset.tooltip = activity.label;
    dot.setAttribute("role", "img");
    dot.tabIndex = 0;
    dot.setAttribute("aria-label", activity.label);
    footer.append(dot);
  }
  title.append(heading, categoryLabel);
  if (Number.isInteger(project.stars)) {
    const count = numberFormat.format(project.stars);
    const stars = element("div", "stars");
    stars.title = `${count} GitHub stars`;
    const icon = element("span", "star-icon");
    icon.setAttribute("role", "img");
    icon.setAttribute("aria-label", "GitHub stars:");
    stars.append(icon, count);
    footer.append(stars);
  }
  identity.append(icon, title);
  const links = element("div", "project-links");
  if (project.repo_url) {
    const host = new URL(project.repo_url).hostname.toLowerCase();
    const label = host === "github.com" ? "GitHub" : host === "gitlab.com" ? "GitLab" : "Repository";
    links.append(projectLink(project.repo_url, label));
  }
  if (project.website_url) links.append(projectLink(project.website_url, "Website"));
  identity.append(links);
  article.append(identity, element("p", "description", project.description), footer);
  if (project.screenshot) {
    const button = element("button", "thumbnail");
    button.type = "button";
    button.title = `Preview ${project.name}`;
    button.setAttribute("aria-label", button.title);
    button.setAttribute("aria-haspopup", "dialog");
    const screenshot = element("img", "screenshot");
    screenshot.alt = "";
    screenshot.loading = "lazy";
    screenshot.referrerPolicy = "no-referrer";
    screenshot.addEventListener("error", () => button.remove(), { once: true });
    screenshot.src = project.screenshot;
    button.append(screenshot);
    button.addEventListener("click", () => {
      preview.querySelector("strong").textContent = project.name;
      const image = preview.querySelector("img");
      image.referrerPolicy = "no-referrer";
      image.src = project.screenshot;
      image.alt = `${project.name} screenshot`;
      preview.showModal();
    });
    footer.append(button);
  }
  return article;
}

async function start() {
  const response = await fetch("./catalog.json", { cache: "no-cache" });
  if (!response.ok) throw new Error(`Catalog request failed: ${response.status}`);
  const { categories, projects } = await response.json();
  const hasStars = projects.some(project => Number.isInteger(project.stars));
  for (const name of categories) {
    category.add(new Option(name, name));
  }
  const defaults = new Map(fields.map(field => [field, field.type === "checkbox" ? "" : field.value]));
  if (categories.includes("Apps")) defaults.set(category, "Apps");
  const tagNames = [...new Set(projects.flatMap(project => project.tags ?? []))].sort(collator.compare);
  let selectedTag = "";
  const tagButtons = new Map();
  for (const name of tagNames) {
    const button = element("button", "", name);
    button.type = "button";
    button.append(element("span"));
    button.addEventListener("click", () => {
      selectedTag = selectedTag === name ? "" : name;
      tagToggle.ariaExpanded = "false";
      render();
      if (!selectedTag && tagToggle.offsetWidth) tagToggle.focus();
      saveFilters();
    });
    tags.append(button);
    tagButtons.set(name, button);
  }
  const cards = new Map();
  function render() {
    starNote.hidden = sort.value !== "stars" || hasStars;
    const words = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
    const candidates = projects.filter(project => {
      if (!includeArchived.checked && project.archived) return false;
      if (category.value && project.category !== category.value) return false;
      const text = `${project.name} ${project.description}`.toLowerCase();
      return words.every(word => text.includes(word));
    });
    tagFilter.hidden = !tagNames.length || (category.value !== "" && category.value !== "Apps");
    if (tagFilter.hidden) {
      selectedTag = "";
      tagToggle.ariaExpanded = "false";
    }
    const counts = new Map();
    for (const project of candidates) {
      for (const name of project.tags ?? []) counts.set(name, (counts.get(name) ?? 0) + 1);
    }
    for (const [name, button] of tagButtons) {
      button.setAttribute("aria-pressed", name === selectedTag);
      button.querySelector("span").textContent = counts.get(name) ?? 0;
    }
    const matches = selectedTag
      ? candidates.filter(project => project.tags?.includes(selectedTag))
      : candidates;
    matches.sort((a, b) => {
      if (sort.value === "stars") {
        const byStars = (b.stars ?? -1) - (a.stars ?? -1);
        if (byStars) return byStars;
      }
      return collator.compare(a.name, b.name);
    });
    results.replaceChildren(...matches.map(project => {
      if (!cards.has(project)) cards.set(project, card(project));
      return cards.get(project);
    }));
    status.textContent = matches.length
      ? `${matches.length} of ${projects.length} projects`
      : "No projects match. Try a different search or filter.";
  }

  function restore() {
    const params = new URLSearchParams(location.search);
    const tag = params.get("tag");
    selectedTag = tagButtons.has(tag) ? tag : "";
    for (const field of fields) {
      const value = params.get(field.id) ?? defaults.get(field);
      if (field.type === "checkbox") field.checked = value === field.value;
      else field.value = value;
      if (field instanceof HTMLSelectElement && field.selectedIndex < 0) field.value = defaults.get(field);
    }
    render();
  }

  function saveFilters() {
    const url = new URL(location.href);
    url.searchParams.delete("view");
    url.searchParams.delete("type");
    if (selectedTag) url.searchParams.set("tag", selectedTag);
    else url.searchParams.delete("tag");
    for (const field of fields) {
      const value = field.type === "checkbox" && !field.checked ? "" : field.value;
      if (value === defaults.get(field)) url.searchParams.delete(field.id);
      else url.searchParams.set(field.id, value);
    }
    history.replaceState(null, "", url);
  }
  form.addEventListener("input", () => {
    render();
    saveFilters();
  });
  form.addEventListener("submit", event => event.preventDefault());
  window.addEventListener("popstate", restore);
  restore();
}

start().catch(error => {
  status.textContent = "Could not load the catalog. Build it and serve the dist directory over HTTP.";
  console.error(error);
});
