export interface Project {
  name: string;
  description: string;
  category: string;
  tags?: string[];
  repo_url?: string;
  website_url?: string;
  icon?: string;
  screenshot?: string;
  stars?: number;
  archived?: boolean;
  last_commit_at?: string | null;
  added_at?: string | null;
}

export interface Catalog {
  categories: string[];
  projects: Project[];
}

export const sorts = {
  stars: "Stars",
  updated: "Updated",
  added: "Added",
  az: "Name",
};
export type Sort = keyof typeof sorts;

function isSort(value: string | null): value is Sort {
  return value !== null && Object.hasOwn(sorts, value);
}

export interface Filters {
  category: string;
  query: string;
  tag: string;
  archived: boolean;
  sort: Sort;
}

export function supportsTags(category: string) {
  return !category || category === "Apps";
}

export function readFilters(categories: string[], names: string[], defaultCategory: string): Filters {
  const params = new URLSearchParams(location.search);
  const request = params.get("category");
  const category = request !== null && categories.includes(request) ? request : defaultCategory;
  const tag = params.get("tag") ?? "";
  const sort = params.get("sort");
  return {
    category,
    tag: supportsTags(category) && names.includes(tag) ? tag : "",
    query: params.get("q") ?? "",
    archived: params.get("archived") === "1",
    sort: isSort(sort) ? sort : "stars",
  };
}

export function writeFilters(filters: Filters, defaultCategory: string) {
  const url = new URL(location.href);
  const params = url.searchParams;
  for (const key of ["view", "type", "category", "tag", "q", "sort", "archived"]) params.delete(key);
  if (filters.category !== defaultCategory) params.set("category", filters.category);
  if (filters.tag) params.set("tag", filters.tag);
  if (filters.query) params.set("q", filters.query);
  if (filters.sort !== "stars") params.set("sort", filters.sort);
  if (filters.archived) params.set("archived", "1");
  history.replaceState(null, "", url);
}

export const collator = new Intl.Collator("en", { sensitivity: "base", numeric: true });

function compareNewest(a?: string | null, b?: string | null): number {
  const left = a ? Date.parse(a) : Number.NaN;
  const right = b ? Date.parse(b) : Number.NaN;
  const hasLeft = Number.isFinite(left);
  const hasRight = Number.isFinite(right);
  if (hasLeft && hasRight) return right - left;
  if (hasLeft) return -1;
  if (hasRight) return 1;
  return 0;
}

export function projectOrders(projects: Project[]): Record<Sort, Project[]> {
  const az = projects.toSorted((a, b) => collator.compare(a.name, b.name));
  // Stable sort preserves name order for ties, including missing counts or dates.
  const stars = az.toSorted((a, b) => (b.stars ?? -1) - (a.stars ?? -1));
  const updated = az.toSorted((a, b) => compareNewest(a.last_commit_at, b.last_commit_at));
  const added = az.toSorted((a, b) => compareNewest(a.added_at, b.added_at));
  return { az, stars, updated, added };
}

export function filterProjects(projects: Project[], names: string[], filters: Filters) {
  const { category, query, tag, archived } = filters;
  const words = query.trim().toLowerCase().split(/\s+/);
  const categories = new Map<string, number>();
  const tags = new Map<string, number>([["", 0], ...names.map(name => [name, 0] as const)]);
  const matches = new Set<Project>();
  for (const project of projects) {
    if (!archived && project.archived) continue;
    const text = `${project.name} ${project.description}`.toLowerCase();
    if (!words.every(word => text.includes(word))) continue;

    // Each facet counts matches before applying its own selection.
    for (const key of ["", project.category]) categories.set(key, (categories.get(key) ?? 0) + 1);
    if (category && project.category !== category) continue;
    for (const key of ["", ...(project.tags ?? [])]) tags.set(key, (tags.get(key) ?? 0) + 1);
    if (!tag || project.tags?.includes(tag)) matches.add(project);
  }
  return { categories, tags, matches };
}
