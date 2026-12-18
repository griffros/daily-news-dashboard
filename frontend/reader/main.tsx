/// <reference types="vite/client" />
import { createRoot } from "react-dom/client";
import { useState, useEffect, useRef, useLayoutEffect } from "react";
import { motion } from "motion/react";
import {
  Sunrise,
  Newspaper,
  Compass,
  Bookmark,
  Archive,
  Settings2,
  Activity,
  Search,
  RefreshCw,
  ArrowUpRight,
  ArrowLeft,
  ArrowRight,
  Check,
  Plus,
  Flag,
  MinusCircle,
  Sun,
  Moon,
  Radio,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import type { Bridge, State, Story, Settings } from "./schema";
import "./reader.css";

const menu = {
  Today: Newspaper,
  Explore: Compass,
  Following: Radio,
  Saved: Bookmark,
  Archive,
  "Source health": Activity,
  Settings: Settings2,
};
type Page = keyof typeof menu;
const topics = ["AI", "Technology", "Economy", "Business", "Security", "Money"];
const date = (iso: string) =>
  iso
    ? new Date(iso.length === 10 ? iso + "T12:00" : iso).toLocaleDateString(
        "en-US",
        { weekday: "long", month: "long", day: "numeric", year: "numeric" },
      )
    : "Undated";
const time = (iso: string) =>
  iso
    ? new Date(iso).toLocaleTimeString("en-US", {
        hour: "numeric",
        minute: "2-digit",
      })
    : "—";
const toggle = (a: string[], v: string) =>
  a.includes(v) ? a.filter((x) => x !== v) : [...a, v];
const demo = import.meta.env.MODE === "fixture" && location.search === "?demo";
function overview(s: Story) {
  const first = Array.from(
    new Intl.Segmenter("en", { granularity: "sentence" }).segment(s.text),
  )[0]?.segment.trim();
  return first && first.length <= 220 && /[.!?]$/.test(first)
    ? first
    : s.title.replace(/([^.!?])$/, "$1.");
}
const root = createRoot(document.getElementById("root")!);
const startup = (message: string) =>
  root.render(
    <main aria-live="polite">
      <Sunrise />
      <h2>Daily News Dashboard</h2>
      {message}
    </main>,
  );
startup("Opening your edition…");
async function start(api: Bridge) {
  try {
    const initial = await api.state();
    root.render(
      <>
        <App api={api} initial={initial} />
      </>,
    );
  } catch {
    startup(
      "Could not open the local archive. Check the data folder and restart.",
    );
  }
}
if (import.meta.env.MODE === "fixture" && demo)
  void import("./preview").then((m) => start(m.preview));
else if (window.pywebview) void start(window.pywebview.api);
else
  window.addEventListener(
    "pywebviewready",
    () => void start(window.pywebview!.api),
    { once: true },
  );

function App({ api, initial }: { api: Bridge; initial: State }) {
  const [state, set] = useState(initial),
    [page, pageTo] = useState<Page>("Today"),
    [active, open] = useState<Story | null>(null);
  const [busy, loading] = useState(false),
    [notice, say] = useState(""),
    [q, query] = useState(""),
    [topic, filter] = useState(""),
    [unread, only] = useState(false);
  const [past, archive] = useState<State | null>(null);
  const search = useRef<HTMLInputElement>(null),
    back = useRef<HTMLButtonElement>(null),
    pos = useRef(0),
    focus = useRef<HTMLElement | null>(null);
  const { settings: p, usage } = state;
  const ed = page === "Archive" && past ? past.edition : state.edition;
  const [matches, results] = useState<Story[]>([]);
  useEffect(() => {
    if (page !== "Archive" || !q.trim() || !api.search) return;
    let alive = true;
    const timer = setTimeout(
      () =>
        api
          .search?.(q.trim())
          .then((rows) => {
            if (alive) results(rows);
          })
          .catch(catchError),
      160,
    );
    return () => {
      alive = false;
      clearTimeout(timer);
    };
  }, [q, page, api]);
  const { stories, explore } = ed;
  const all = [...stories, ...explore];
  const saved = (s: Story) => state.saved.some((x) => x.id === s.id);
  const read = (s: Story) => state.read.includes(s.id);
  const catchError = () =>
    say("Unable to complete that action. Please try again.");
  async function refresh() {
    loading(true);
    say("");
    try {
      set(await api.refresh());
    } catch {
      say("Refresh failed. Your last edition is still available.");
    } finally {
      loading(false);
    }
  }
  useEffect(() => {
    if (initial.stale) void refresh();
  }, []);
  useLayoutEffect(() => {
    document.documentElement.classList.toggle("dark", p.dark);
  }, [p.dark]);
  useLayoutEffect(() => {
    if (active) {
      window.scrollTo(0, 0);
      back.current?.focus();
    } else {
      window.scrollTo(0, pos.current);
      const restored = Array.from(
        document.querySelectorAll<HTMLElement>("[data-story]"),
      ).find(
        (el) =>
          el.dataset.story === focus.current?.dataset.story &&
          el.dataset.control === focus.current?.dataset.control,
      );
      restored?.focus({ preventScroll: true });
    }
  }, [active]);
  function nav(next: Page) {
    if (next === "Archive" && !state.edition.created && state.dates[0])
      api.state(state.dates[0]).then(archive).catch(catchError);
    pageTo(next);
    open(null);
    pos.current = 0;
    focus.current = null;
    window.scrollTo(0, 0);
    filter("");
    query("");
    only(false);
    say("");
  }
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (e.ctrlKey && e.key.toLowerCase() === "k") {
        e.preventDefault();
        nav("Explore");
        requestAnimationFrame(() => search.current?.focus());
      }
      if (e.key === "Escape") {
        open(null);
        say("");
      }
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, []);
  function configure(delta: Partial<Settings>) {
    api
      .configure({ ...p, ...delta })
      .then(set)
      .catch(catchError);
  }
  function mark(s: Story, key: "saved" | "read") {
    api
      .mark(s.id, key, key === "saved" ? !saved(s) : !read(s), s.day || ed.day)
      .then(set)
      .catch(catchError);
  }
  function show(s: Story) {
    pos.current = window.scrollY;
    focus.current = document.activeElement as HTMLElement;
    open(s);
    if (!read(s)) mark(s, "read");
  }
  function save(s: Story) {
    return (
      <Button
        variant="ghost"
        size="icon"
        aria-label={saved(s) ? "Unsave" : "Save"}
        aria-pressed={saved(s)}
        onClick={() => mark(s, "saved")}
      >
        <Bookmark fill={saved(s) ? "currentColor" : "none"} />
      </Button>
    );
  }
  function meta(s: Story) {
    return (
      <div className="meta">
        {s.source} ·{" "}
        {s.published
          ? new Date(s.published).toLocaleDateString("en-US", {
              month: "short",
              day: "numeric",
            }) +
            " · " +
            time(s.published)
          : "Undated"}{" "}
        ·{" "}
        {s.text
          ? Math.ceil(s.text.split(/\s+/).length / 200) + " min"
          : "Link only"}
        {s.origins > 1 ? " · " + s.origins + " origins" : ""}
        {read(s) ? " · Read" : ""}
      </div>
    );
  }
  function row(s: Story, i: number, lead = false) {
    return (
      <section key={(s.day ?? "") + s.id} className={lead ? "lead" : "row"}>
        <div className="eyebrow">
          {!lead && <span>{String(i + 1).padStart(2, "0")}</span>}
          {s.day && date(s.day.replace("V1-", ""))}{" "}
          {s.change ? "Update  /  " : ""}
          {s.topic}
          {save(s)}
        </div>
        <h2>
          <button
            type="button"
            data-story={(s.day ?? "") + s.id}
            data-control="title"
            onClick={() => show(s)}
          >
            {s.title}
          </button>
        </h2>
        {lead && <p>{s.text}</p>}
        {meta(s)}
        {lead && (
          <Button
            className="read"
            data-story={(s.day ?? "") + s.id}
            data-control="read"
            onClick={() => show(s)}
          >
            Read story <ArrowRight />
          </Button>
        )}
      </section>
    );
  }
  const list = (
    page === "Saved"
      ? state.saved
      : page === "Following"
        ? all.filter((s) => p.followed.includes(s.topic))
        : page === "Explore"
          ? q
            ? all
            : explore
          : page === "Archive" && q.trim() && api.search
            ? matches
            : stories
  ).filter(
    (s) =>
      (!topic || s.topic === topic) &&
      (!unread || !read(s)) &&
      ((page === "Archive" && !!q.trim() && !!api.search) ||
        [s.title, s.text, s.topic, s.source]
          .join(" ")
          .toLowerCase()
          .includes(q.trim().toLowerCase())),
  );
  function check(label: string, value: boolean, change: () => void) {
    return (
      <label htmlFor={label.replaceAll(" ", "-")}>
        <Checkbox
          id={label.replaceAll(" ", "-")}
          checked={value}
          onCheckedChange={change}
        />
        {label}
      </label>
    );
  }
  function reader(s: Story) {
    return (
      <motion.article
        initial={
          matchMedia("(prefers-reduced-motion: reduce)").matches
            ? false
            : { opacity: 0.4 }
        }
        animate={{ opacity: 1 }}
      >
        <Button
          ref={back}
          variant="ghost"
          onClick={() => {
            open(null);
            say("");
          }}
        >
          <ArrowLeft />
          Back to {page}
        </Button>
        <div className="eyebrow">
          {s.topic} &nbsp; / &nbsp; {s.kind}
          {save(s)}
        </div>
        <h1>{s.title}</h1>
        {meta(s)}
        {s.change && (
          <p>
            <b>What changed</b> {s.change}
          </p>
        )}
        <h3>
          {s.brief
            ? "AI-selected excerpts"
            : s.kind === "Imported"
              ? "Historical summary"
              : s.text
                ? "Excerpt from " + s.source
                : "Link only"}
        </h3>
        <p>
          {s.brief ||
            s.text ||
            "No excerpt available. Read the original at the publisher."}
        </p>
        <h3>Sources</h3>
        {s.evidence.map((a) => (
          <div key={a.id} className="evidence">
            <button
              type="button"
              onClick={() =>
                api
                  .original(a.id)
                  .then((ok) =>
                    say(
                      ok ? "" : "Original unavailable. Check your connection.",
                    ),
                  )
                  .catch(catchError)
              }
            >
              {a.source} <ArrowUpRight size={16} /> {a.title}
            </button>
            <div className="meta">
              {a.kind} · {date(a.published)}
              {s.citations?.includes(a.id) ? " · Cited" : ""}
            </div>
          </div>
        ))}
        <div className="tools">
          <Button variant="outline" onClick={() => mark(s, "read")}>
            <Check />
            {read(s) ? "Mark unread" : "Mark read"}
          </Button>
          <Button
            variant="outline"
            onClick={() => configure({ followed: toggle(p.followed, s.topic) })}
          >
            <Plus />
            {p.followed.includes(s.topic) ? "Unfollow" : "Follow"} {s.topic}
          </Button>
          <Button
            variant="ghost"
            onClick={() => configure({ less: toggle(p.less, s.id) })}
          >
            <MinusCircle />
            {p.less.includes(s.id) ? "Undo show less" : "Show less"}
          </Button>
          <Button
            variant="ghost"
            onClick={() =>
              configure({ duplicates: toggle(p.duplicates, s.id) })
            }
          >
            <Flag />
            {p.duplicates.includes(s.id) ? "Undo report" : "Report duplicate"}
          </Button>
        </div>
      </motion.article>
    );
  }
  function preferences() {
    return (
      <div className="prefs">
        <h2>Settings</h2>
        <h3>Reading</h3>
        {check("Dark theme", p.dark, () => configure({ dark: !p.dark }))}
        <label>
          Morning stories{" "}
          <select
            value={p.target}
            onChange={(e) => configure({ target: +e.target.value })}
          >
            {[6, 7, 8, 9, 10].map((n) => (
              <option key={n}>{n}</option>
            ))}
          </select>
        </label>
        <h3>Following & relevance</h3>
        {topics.map((t) => (
          <div className="setting" key={t}>
            {check(t, p.followed.includes(t), () =>
              configure({ followed: toggle(p.followed, t) }),
            )}
            <select
              aria-label={t + " relevance"}
              value={p.weights[t] ?? 1}
              onChange={(e) =>
                configure({ weights: { ...p.weights, [t]: +e.target.value } })
              }
            >
              <option value={0}>Less</option>
              <option value={1}>Normal</option>
              <option value={2}>More</option>
            </select>
          </div>
        ))}
        <Button
          variant="outline"
          onClick={() => configure({ less: [], duplicates: [] })}
        >
          Reset story feedback
        </Button>
        <h3>Publishers</h3>
        {state.sources
          .filter((a) => a.enabled)
          .map((a) => (
            <div key={a.id}>
              {check(a.name, !p.disabled.includes(a.id), () =>
                configure({ disabled: toggle(p.disabled, a.id) }),
              )}
            </div>
          ))}
        <h3>Summaries · {usage.provider}</h3>
        <p>
          Local excerpts are free. The bundled feeds do not permit sending
          content to OpenAI. OpenAI uses a separate API key and only eligible
          evidence. The monthly limit applies to this app alone.
        </p>
        {check("Allow paid OpenAI requests", p.ai, () =>
          configure({ ai: !p.ai }),
        )}
        <label>
          Model
          <select
            value={p.model}
            onChange={(e) => configure({ model: e.target.value })}
          >
            <option>gpt-5-nano</option>
            <option>gpt-4.1-nano</option>
          </select>
        </label>
        <label>
          Monthly limit
          <select
            value={p.budget}
            onChange={(e) => configure({ budget: +e.target.value })}
          >
            {[0, 0.25, 0.5, 1, 2, 5].map((n) => (
              <option key={n} value={n}>
                ${n}
              </option>
            ))}
          </select>
        </label>
        <p>
          ${usage.spent.toFixed(4)} spent or reserved · $
          {usage.remaining.toFixed(4)} remaining
        </p>
      </div>
    );
  }
  const Icon = p.dark ? Sun : Moon;
  return (
    <>
      <aside>
        <div className="brand">
          <Sunrise />
          <strong>Daily News</strong>
        </div>
        <Button
          className="search"
          variant="outline"
          onClick={() => {
            nav("Explore");
            requestAnimationFrame(() => search.current?.focus());
          }}
        >
          <Search />
          <span>Search</span>
          <kbd>Ctrl K</kbd>
        </Button>
        {(Object.keys(menu) as Page[]).map((name) => {
          const I = menu[name];
          return (
            <Button
              key={name}
              aria-label={name}
              aria-current={name === page ? "page" : undefined}
              variant="ghost"
              onClick={() => nav(name)}
            >
              <I />
              <span>{name}</span>
            </Button>
          );
        })}
      </aside>
      <main>
        <header>
          <div>
            <b>
              {active ? "Reader" : page}
              {demo ? " · DEMO" : ""}
            </b>
            <small>{date(ed.day.replace("V1-", ""))}</small>
          </div>
          <div className="tools">
            <small title={date(state.checked)}>
              {busy
                ? "Refreshing…"
                : state.checked
                  ? "Checked " + time(state.checked)
                  : "No refresh yet"}
            </small>
            <Button
              aria-label="Toggle theme"
              variant="ghost"
              size="icon"
              onClick={() => configure({ dark: !p.dark })}
            >
              <Icon />
            </Button>
            <Button variant="outline" disabled={busy} onClick={refresh}>
              <RefreshCw className={busy ? "spin" : ""} />
              Refresh
            </Button>
          </div>
        </header>
        {(notice ||
          state.message ||
          (state.stale && ed.created && page === "Today")) && (
          <div aria-live="polite" className="notice">
            {notice || state.message || "Showing the last saved edition."}
          </div>
        )}
        {active ? (
          reader(active)
        ) : page === "Settings" ? (
          preferences()
        ) : page === "Source health" ? (
          <div className="prefs">
            <h2>Source health</h2>
            <p>
              Last successful check · {date(state.checked)}{" "}
              {time(state.checked)}
            </p>
            {state.health.map((h) => (
              <p key={h.id}>
                <b>{h.name}</b> · {h.status} · {h.count} items
                <br />
                <small>
                  Last success · {date(h.lastSuccess)} {time(h.lastSuccess)}
                </small>
              </p>
            ))}
            <h3>Selection notes</h3>
            {all.map((s) => (
              <p key={s.id}>
                {s.title}
                <br />
                <small>
                  {s.score} / 100 · {s.reason}
                </small>
              </p>
            ))}
          </div>
        ) : page === "Today" && stories.length ? (
          <>
            <div className="mast">
              <h1>Morning edition</h1>
              <small>
                {stories.length} stories &nbsp; / &nbsp; {time(ed.created)}
              </small>
            </div>
            <div className="overview">
              {stories
                .slice(stories.length > 2 ? 1 : 0, stories.length > 2 ? 3 : 2)
                .map((s) => (
                  <button
                    type="button"
                    key={s.id}
                    data-story={(s.day ?? "") + s.id}
                    data-control="overview"
                    onClick={() => show(s)}
                  >
                    {overview(s)}
                  </button>
                ))}
            </div>
            <div className="front">
              {row(stories[0], 0, true)}
              <div className="side">
                {stories.slice(1, 4).map((s, i) => row(s, i + 1))}
              </div>
            </div>
            {["More to read", "Updates"].map((title, i) => {
              const rows = stories
                .slice(4)
                .filter((s) => Number(!!s.change) === i);
              return rows.length ? (
                <div key={title}>
                  <h3>{title}</h3>
                  {rows.map((s) => row(s, stories.indexOf(s)))}
                </div>
              ) : null;
            })}
          </>
        ) : (
          <>
            <div className="mast">
              <h1>{page === "Today" ? "Morning edition" : page}</h1>
            </div>
            {page !== "Today" && (
              <div className="tools filters">
                {page === "Archive" && !q.trim() && (
                  <select
                    aria-label="Edition"
                    value={ed.day}
                    onChange={(e) =>
                      api.state(e.target.value).then(archive).catch(catchError)
                    }
                  >
                    {state.dates.map((d) => (
                      <option key={d} value={d}>
                        {date(d.replace("V1-", ""))}
                        {d.startsWith("V1") ? " · Imported" : ""}
                      </option>
                    ))}
                  </select>
                )}
                <Input
                  ref={search}
                  placeholder={
                    page === "Archive"
                      ? "Search across all editions"
                      : "Search titles, sources and excerpts"
                  }
                  aria-label="Search stories"
                  value={q}
                  onChange={(e) => query(e.target.value)}
                />
                <select
                  aria-label="Topic"
                  value={topic}
                  onChange={(e) => filter(e.target.value)}
                >
                  <option value="">All topics</option>
                  {[...new Set([...topics, ...list.map((s) => s.topic)])].map(
                    (t) => (
                      <option key={t}>{t}</option>
                    ),
                  )}
                </select>
                {check("Unread", unread, () => only(!unread))}
              </div>
            )}
            {list.length ? (
              list.map((s, i) => row(s, i))
            ) : (
              <div className="empty">
                <Sunrise />
                <h2>
                  {busy
                    ? "Gathering stories…"
                    : q || topic || unread
                      ? "No matching stories"
                      : page === "Following"
                        ? "Follow a topic in Settings"
                        : page === "Saved"
                          ? "Bookmark a story to read offline"
                          : page === "Today"
                            ? "Your first edition"
                            : "No stories here yet"}
                </h2>
                {page === "Today" && !busy && (
                  <Button onClick={refresh}>Refresh news</Button>
                )}
              </div>
            )}
          </>
        )}
      </main>
    </>
  );
}
