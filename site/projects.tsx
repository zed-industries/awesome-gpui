import { memo, useRef, useState, type CSSProperties } from "react";
import { Dialog } from "@base-ui/react/dialog";
import type { Project } from "./catalog";

type ProjectProps = { project: Project };
type SelectTag = (tag: string) => void;
const preview = Dialog.createHandle<Project>();
const hues = [225, 12, 185, 269, 150, 30, 337, 201, 258];

function Icon({ project, lazy = true }: ProjectProps & { lazy?: boolean }) {
  const [failed, setFailed] = useState(false);
  return <span className="icon" aria-hidden="true">
    {!failed && project.icon && project.icon !== project.screenshot
      ? <img alt="" loading={lazy ? "lazy" : "eager"} decoding="async" referrerPolicy="no-referrer"
          src={project.icon} onError={() => setFailed(true)} />
      : project.name[0].toUpperCase()}
  </span>;
}

function Artwork({ project, large = false }: ProjectProps & { large?: boolean }) {
  const [failed, setFailed] = useState(false);
  const { name, screenshot } = project;
  let hash = 0;
  for (const char of name) hash = (hash * 31 + char.codePointAt(0)!) >>> 0;
  const image = !failed && screenshot && <img className="screenshot" alt="" src={screenshot}
    loading={large ? "eager" : "lazy"} decoding="async" referrerPolicy="no-referrer" onError={() => setFailed(true)} />;
  const props = {
    className: image ? "media" : "media cover",
    style: { "--hue": hues[hash % hues.length] } as CSSProperties,
  };
  const cover = <span className="cover-name">{name}</span>;
  if (large) return <div {...props} id="preview-media">
    {image ? <a className="original" href={screenshot} target="_blank" rel="noreferrer"
      title="Open full-size screenshot ↗" aria-label={`Open full-size ${name} screenshot in a new tab`}>{image}</a> : cover}
  </div>;
  return <Dialog.Trigger {...props} handle={preview} payload={project} aria-label={`Preview ${name}`}>
    <Icon project={project} />{image || cover}
  </Dialog.Trigger>;
}

const hosts = new Map([["github.com", "GitHub"], ["gitlab.com", "GitLab"], ["tangled.org", "Tangled"]]);

function ProjectLink({ url, label }: { url: string; label: string }) {
  return <a href={url} title={url} aria-label={label} className="project-link">
    <span className={`link-icon ${label.toLowerCase()}`} aria-hidden="true" />
  </a>;
}

function Links({ project }: ProjectProps) {
  const { repo_url, website_url } = project;
  const host = repo_url && new URL(repo_url).hostname.replace(/^www\./, "");
  return <div className="project-links">
    {repo_url && host && <ProjectLink url={repo_url} label={hosts.get(host) ?? "Repository"} />}
    {website_url && <ProjectLink url={website_url} label="Website" />}
  </div>;
}

function Category({ project, onTag }: ProjectProps & { onTag?: SelectTag }) {
  return <span className="category">{project.category}
    {project.tags?.map(tag => <span key={tag} className="tag-entry">
      {onTag ? <button className="tag" onClick={() => onTag(tag)}>{tag}</button> : tag}
    </span>)}
  </span>;
}

function Stars({ project }: ProjectProps) {
  if (project.stars == null) return null;
  const count = project.stars.toLocaleString("en");
  const title = `${count} GitHub stars`;
  return <span className="stars" title={title} aria-label={title}>{count}</span>;
}

function commitAge(days: number) {
  if (days <= 0) return "Today";
  if (days === 1) return "Yesterday";
  if (days < 7) return `${days}d ago`;
  if (days < 30) return `${Math.floor(days / 7)}w ago`;
  if (days < 365) return `${Math.floor(days / 30)}mo ago`;
  return `${Math.floor(days / 365)}y ago`;
}

function Activity({ project }: ProjectProps) {
  if (project.archived) return <span className="activity archived">Archived</span>;
  if (!project.last_commit_at) return null;
  const date = new Date(project.last_commit_at);
  if (!Number.isFinite(date.getTime())) return null;
  const today = new Date();
  const day = (d: Date) => Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86_400_000;
  const days = day(today) - day(date);
  const months = (today.getFullYear() - date.getFullYear()) * 12 + today.getMonth() - date.getMonth();
  const recent = months < 6 || (months === 6 && date.getDate() >= today.getDate());
  const level = days <= 30 ? "active" : recent ? "quiet" : "dormant";
  const title = `Last commit: ${date.toLocaleDateString()}`;
  return <span className={`activity ${level}`} title={title} aria-label={title}>{commitAge(days)}</span>;
}

function Added({ project }: ProjectProps) {
  if (!project.added_at) return null;
  const date = new Date(project.added_at);
  if (!Number.isFinite(date.getTime())) return null;
  const formatted = date.toLocaleDateString("en", { year: "numeric", month: "short", day: "numeric" });
  const title = `Added to catalog: ${date.toLocaleDateString()}`;
  return <span className="added" title={title} aria-label={title}>Added {formatted}</span>;
}

const Card = memo(function Card({ project, onTag, hidden }: ProjectProps & { onTag: SelectTag; hidden: boolean }) {
  // Mount on first match, then keep the same images in the DOM across filters.
  const [seen, setSeen] = useState(!hidden);
  if (!seen) {
    if (hidden) return null;
    setSeen(true);
  }
  return <article className="card" hidden={hidden}>
    <Artwork project={project} />
    <div className="identity">
      <h2><a href={project.repo_url ?? project.website_url}>{project.name}</a></h2>
      <Links project={project} />
      <Stars project={project} />
    </div>
    <p className="excerpt">{project.description}</p>
    <div className="facts"><Category project={project} onTag={onTag} /><Activity project={project} /></div>
  </article>;
});

function Preview({ project }: ProjectProps) {
  const openedWithKeyboard = useRef(false);
  const popup = useRef<HTMLDivElement>(null);
  return <Dialog.Portal>
    <Dialog.Backdrop className="backdrop" />
    <Dialog.Popup id="preview" ref={popup}
      initialFocus={method => {
        // Escape shouldn't give a pointer-opened thumbnail a keyboard focus ring.
        openedWithKeyboard.current = method === "keyboard";
        return method === "touch" ? popup.current : true;
      }}
      finalFocus={() => openedWithKeyboard.current}>
      <div className="preview-layout">
        <div className="details">
          <div className="identity"><Icon project={project} lazy={false} /><Dialog.Title>{project.name}</Dialog.Title></div>
          <Dialog.Close aria-label="Close preview">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 5l14 14M19 5 5 19"/></svg>
          </Dialog.Close>
          <div className="facts">
            <Category project={project} />
            <div className="metadata"><Stars project={project} /><Activity project={project} /><Added project={project} /></div>
          </div>
          <Dialog.Description className="description">{project.description}</Dialog.Description>
          <Links project={project} />
        </div>
        <Artwork project={project} large />
      </div>
    </Dialog.Popup>
  </Dialog.Portal>;
}

interface GalleryProps {
  projects: Project[];
  matches: Set<Project>;
  onTag: SelectTag;
}

export function Gallery({ projects, matches, onTag }: GalleryProps) {
  return <>
    <section id="results" className="grid" aria-label="Projects">
      {projects.map(project => <Card key={project.repo_url ?? project.website_url}
        project={project} hidden={!matches.has(project)} onTag={onTag} />)}
    </section>
    <Dialog.Root handle={preview}>
      {({ payload }) => payload && <Preview project={payload} />}
    </Dialog.Root>
  </>;
}
