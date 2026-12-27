import { useCallback, useEffect, useMemo, useRef, useState, type RefObject } from "react";
import { createRoot } from "react-dom/client";
import { collator, filterProjects, projectOrders, readFilters, supportsTags, writeFilters, type Catalog, type Filters } from "./catalog";
import { SortPicker, TagPicker } from "./controls";
import { Gallery } from "./projects";

interface HeaderProps {
  search: RefObject<HTMLInputElement | null>;
  query: string;
  onSearch: () => void;
}

function Header({ search, query, onSearch }: HeaderProps) {
  useEffect(() => {
    function shortcut(event: KeyboardEvent) {
      if (event.key !== "/" || event.metaKey || event.ctrlKey || event.altKey ||
          event.target instanceof HTMLInputElement || document.querySelector("#preview")) return;
      event.preventDefault();
      search.current?.focus();
    }
    document.addEventListener("keydown", shortcut);
    return () => document.removeEventListener("keydown", shortcut);
  }, [search]);
  return <header>
    <h1>Awesome GPUI</h1>
    <label className="search">
      <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/></svg>
      <input id="q" type="search" aria-label="Search projects" aria-keyshortcuts="/" placeholder="Search projects…"
        ref={search} defaultValue={query} onChange={onSearch} />
      <kbd>/</kbd>
    </label>
    <a className="contribute" aria-label="Add a project" href="https://github.com/zed-industries/awesome-gpui/blob/main/CONTRIBUTING.md">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 12h16M12 4v16"/></svg>
      <span>Add a project</span>
    </a>
    <p>Explore apps, libraries, and tools built with or for <a href="https://www.gpui.rs">GPUI</a>, the Rust UI framework from the creators of <a href="https://zed.dev">Zed</a> and <a href="https://delta.dev">Delta</a>.</p>
  </header>;
}

function afterPaint(callback: () => void) {
  // Animation callbacks run before paint. Defer the grid work to the next task.
  let timer: number | undefined;
  const frame = requestAnimationFrame(() => {
    timer = window.setTimeout(callback, 0);
  });
  return () => {
    cancelAnimationFrame(frame);
    clearTimeout(timer);
  };
}

function App({ projects, categories, names }: Catalog & { names: string[] }) {
  const nav = useRef<HTMLElement>(null);
  const search = useRef<HTMLInputElement>(null);
  const cancelSearch = useRef<() => void>(() => {});
  const orders = useMemo(() => projectOrders(projects), [projects]);
  const defaultCategory = categories.includes("Apps") ? "Apps" : "";
  const restore = () => readFilters(categories, names, defaultCategory);
  const [filters, setFilters] = useState(restore);
  useEffect(() => {
    const back = () => {
      cancelSearch.current();
      const restored = restore();
      search.current!.value = restored.query;
      setFilters(restored);
    };
    window.addEventListener("popstate", back);
    return () => {
      cancelSearch.current();
      window.removeEventListener("popstate", back);
    };
  }, [categories, names]);

  const { category, query, tag, archived, sort } = filters;
  const update = useCallback((changes: Partial<Omit<Filters, "query">> = {}) => {
    cancelSearch.current();
    // A filter click may precede the pending search, so always read the latest text.
    const next = { category, tag, archived, sort, query: search.current!.value, ...changes };
    if (!supportsTags(next.category)) next.tag = "";
    writeFilters(next, defaultCategory);
    setFilters(next);
    // Show the first result without moving a pinned toolbar under the pointer.
    const top = nav.current!.getBoundingClientRect().bottom;
    if (top < 0) window.scrollBy(0, Math.ceil(top));
  }, [category, tag, archived, sort, defaultCategory]);

  function scheduleSearch() {
    cancelSearch.current();
    cancelSearch.current = afterPaint(update);
  }
  const { categories: counts, tags, matches } = filterProjects(projects, names, filters);
  const selectTag = useCallback((name: string) => {
    update({ tag: tag === name ? "" : name });
    document.getElementById("tag-toggle")?.focus({ preventScroll: true });
  }, [tag, update]);
  function clear() {
    search.current!.value = "";
    update({ tag: "", archived: false });
    const pinned = nav.current!.getBoundingClientRect().bottom <= 0;
    const target = pinned ? document.getElementById("archived") : nav.current?.querySelector<HTMLButtonElement>('[aria-pressed="true"]');
    target?.focus({ preventScroll: true });
  }

  return <>
    <Header search={search} query={query} onSearch={scheduleSearch} />
    <nav ref={nav} id="categories" aria-label="Project category">
      {categories.map(name => <button key={name} aria-pressed={category === name} onClick={() => update({ category: name })}>
        <span className="category-label">
          <span>{name || "All"}</span>
          <span aria-hidden="true">{name || "All"}</span>
        </span>
        <span className="count">{counts.get(name) ?? 0}</span>
      </button>)}
    </nav>
    <div id="filters" role="group" aria-label="Catalog filters">
      <TagPicker tags={tags} value={tag} onChange={selectTag} disabled={!names.length || !supportsTags(category)} />
      <label className="archive-filter">
        <input id="archived" type="checkbox" checked={archived} onChange={event => update({ archived: event.target.checked })} />
        Include archived
      </label>
      {(query || tag || archived) && <button id="clear" onClick={clear}>Clear filters</button>}
      <span id="status" role="status">{matches.size} of {projects.length} projects</span>
      <SortPicker value={sort} onChange={sort => update({ sort })} />
    </div>
    {!projects.some(p => Number.isInteger(p.stars)) &&
      <p id="star-note">No GitHub metadata in this build. Rebuild with <code>--github-metadata</code> to fetch stars and commit dates.</p>}
    {!matches.size && <div id="empty">
      <h2>No projects match</h2>
      <p>Try a different search or filter.</p>
      <button onClick={clear}>Clear filters</button>
    </div>}
    <Gallery projects={orders[sort]} matches={matches} onTag={selectTag} />
  </>;
}

const root = createRoot(document.querySelector("main")!);
async function start() {
  const response = await fetch("./catalog.json", { cache: "no-cache" });
  if (!response.ok) throw new Error(`Catalog request failed: ${response.status}`);
  const { categories, projects }: Catalog = await response.json();
  const names = [...new Set(projects.flatMap(p => p.tags ?? []))].sort(collator.compare);
  root.render(<App projects={projects} categories={["", ...categories]} names={names} />);
}
start().catch(error => {
  console.error(error);
  root.render("Could not load the catalog.");
});
