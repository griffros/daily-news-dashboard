import { useDeferredValue, useEffect, useMemo, useState } from "react"
import { AnimatePresence, motion } from "motion/react"
import {
  AlertTriangle,
  ArrowUpRight,
  BarChart3,
  BookOpenText,
  Bot,
  BrainCircuit,
  CheckCircle2,
  Database,
  FolderOpen,
  Gauge,
  Grid2X2,
  Lightbulb,
  ListFilter,
  RefreshCw,
  Search,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  Users,
} from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardAction, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { ResizableHandle, ResizablePanel, ResizablePanelGroup } from "@/components/ui/resizable"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Select, SelectContent, SelectGroup, SelectItem, SelectTrigger } from "@/components/ui/select"
import { Separator } from "@/components/ui/separator"
import { Skeleton } from "@/components/ui/skeleton"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import { getDashboardApi } from "./bridge"
import type { Article, Brief, DashboardApi } from "./types"

const categoryColors: Record<string, string> = {
  "AI Models / Artificial Intelligence": "#72f29a",
  Technology: "#67d9ff",
  "Economics & Policy": "#f5bd62",
  "Personal Finance / Wealth Building": "#b89cff",
}

const sortLabels: Record<string, string> = {
  "score-desc": "High score first",
  "score-asc": "Low score first",
  newest: "Newest first",
  source: "Source A-Z",
}

const formatDate = (value?: string) => {
  if (!value) return "Unknown date"
  return new Intl.DateTimeFormat("en-US", { month: "long", day: "numeric", year: "numeric" }).format(new Date(`${value}T12:00:00`))
}

const formatSidebarDate = (value?: string) => {
  if (!value) return "Choose a brief"
  return new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric" }).format(new Date(`${value}T12:00:00`))
}

const formatCreated = (value?: string) => {
  if (!value) return "Saved locally"
  return `Generated ${new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" }).format(new Date(value))}`
}

function Brand() {
  return (
    <div className="brand-lockup">
      <div className="brand-orbit" aria-hidden="true"><span /><span /><span /></div>
      <div><strong>Daily</strong><strong>Intelligence</strong></div>
    </div>
  )
}

function Sidebar({
  api,
  brief,
  dates,
  categories,
  selected,
  sort,
  busy,
  status,
  onDate,
  onSort,
  onCategory,
  onRefresh,
}: {
  api: DashboardApi | null
  brief: Brief | null
  dates: string[]
  categories: string[]
  selected: Set<string>
  sort: string
  busy: boolean
  status: string
  onDate: (day: string) => void
  onSort: (value: string) => void
  onCategory: (category: string, checked: boolean) => void
  onRefresh: () => void
}) {
  const counts = useMemo(() => {
    const next = new Map<string, number>()
    brief?.articles.forEach((article) => next.set(article.category, (next.get(article.category) || 0) + 1))
    return next
  }, [brief])

  return (
    <aside className="sidebar-shell">
      <Brand />
      <Button variant="ghost" className="nav-button" data-active="true">
        <Grid2X2 data-icon="inline-start" /> Dashboard
      </Button>
      <Separator />
      <div className="filter-heading"><span>Filters</span><ListFilter /></div>
      <ScrollArea className="filter-scroll">
        <div className="filter-stack">
          <label>Brief date</label>
          <Select value={brief?.date || ""} onValueChange={(value: unknown) => onDate(String(value))}>
            <SelectTrigger className="glass-control"><span className="select-display">{formatSidebarDate(brief?.date)}</span></SelectTrigger>
            <SelectContent><SelectGroup>{dates.map((day) => <SelectItem key={day} value={day}>{formatDate(day)}</SelectItem>)}</SelectGroup></SelectContent>
          </Select>

          <label>Sort by</label>
          <Select value={sort} onValueChange={(value: unknown) => onSort(String(value))}>
            <SelectTrigger className="glass-control"><span className="select-display">{sortLabels[sort]}</span></SelectTrigger>
            <SelectContent><SelectGroup>
              <SelectItem value="score-desc">Score: high to low</SelectItem>
              <SelectItem value="score-asc">Score: low to high</SelectItem>
              <SelectItem value="newest">Newest first</SelectItem>
              <SelectItem value="source">Source A-Z</SelectItem>
            </SelectGroup></SelectContent>
          </Select>

          <div className="category-label"><span>Categories</span><button type="button" onClick={() => categories.forEach((category) => onCategory(category, true))}>Select all</button></div>
          <div className="category-group">
            {categories.map((category) => (
              <label className="category-option" key={category}>
                <Checkbox checked={selected.has(category)} onCheckedChange={(checked: boolean) => onCategory(category, checked)} />
                <span>{category}</span><b>{counts.get(category) || 0}</b>
              </label>
            ))}
          </div>
        </div>
      </ScrollArea>

      <div className="sidebar-footer">
        <Button variant="outline" className="side-action" onClick={onRefresh} disabled={busy}>
          <RefreshCw data-icon="inline-start" className={busy ? "spin" : ""} /> Refresh brief
        </Button>
        <Button variant="outline" className="side-action" onClick={() => api?.open_data_folder()}>
          <FolderOpen data-icon="inline-start" /> Data folder
        </Button>
        <div className="local-status"><i /> <span>{status}</span></div>
      </div>
    </aside>
  )
}

function MetricStrip({ articles, feedIssues }: { articles: Article[]; feedIssues: number }) {
  const sourceCount = new Set(articles.map((article) => article.source)).size
  const highest = Math.max(0, ...articles.map((article) => article.score || 0))
  const metrics = [
    { label: "Articles surfaced", value: articles.length, note: "in this view", icon: BookOpenText, tone: "green" },
    { label: "Highest score", value: highest, note: "relevance", icon: TrendingUp, tone: "green" },
    { label: "Sources tracked", value: sourceCount, note: "publishers", icon: ShieldCheck, tone: "cyan" },
    { label: "Feed issues", value: feedIssues, note: "last refresh", icon: AlertTriangle, tone: feedIssues ? "amber" : "green" },
  ]
  return <section className="metric-strip">{metrics.map((metric) => <div className="metric-cell" key={metric.label} data-tone={metric.tone}><span className="metric-icon"><metric.icon /></span><div><label>{metric.label}</label><strong>{metric.value}</strong><small>{metric.note}</small></div></div>)}</section>
}

function topRows(counter: Map<string, number>, limit = 4) {
  return [...counter.entries()].sort((a, b) => b[1] - a[1]).slice(0, limit)
}

function OverviewRail({ articles }: { articles: Article[] }) {
  const { topics, sources, categories } = useMemo(() => {
    const topics = new Map<string, number>(), sources = new Map<string, number>(), categories = new Map<string, number>()
    articles.forEach((article) => {
      article.matched_topics?.forEach((topic) => topics.set(topic, (topics.get(topic) || 0) + 1))
      sources.set(article.source || "Unknown", (sources.get(article.source || "Unknown") || 0) + 1)
      categories.set(article.category || "Other", (categories.get(article.category || "Other") || 0) + 1)
    })
    return { topics, sources, categories }
  }, [articles])

  const renderList = (rows: [string, number][]) => <ul>{rows.map(([name, count]) => <li key={name}><span>{name}</span><b>{count}</b></li>)}</ul>
  const renderMix = (rows: [string, number][]) => <div className="mix-list">{rows.map(([name, count]) => { const percentage = articles.length ? Math.round((count / articles.length) * 100) : 0; return <div className="mix-row" key={name}><span>{name}</span><div><i style={{ width: `${percentage}%` }} /></div><b>{percentage}%</b></div> })}</div>

  return (
    <section className="overview-rail">
      <div className="intel-cell"><h3><Gauge />Today's overview</h3><p>{articles.length} high-signal updates from {sources.size} sources, ranked for relevance, recency, and practical impact.</p><div className="signal-wave" aria-hidden="true"><span /><span /><span /><span /><span /><span /><span /></div></div>
      <div className="intel-cell"><h3><Sparkles />Trending topics</h3>{renderList(topRows(topics))}</div>
      <div className="intel-cell"><h3><Database />Source mix</h3>{renderList(topRows(sources))}</div>
      <div className="intel-cell"><h3><BarChart3 />Category mix</h3>{renderMix(topRows(categories))}</div>
    </section>
  )
}

function ArticleSection({ title, text, icon: Icon }: { title: string; text?: string; icon: typeof BrainCircuit }) {
  return <div className="article-section"><h4><Icon />{title}</h4><p>{text || "Not available for this article."}</p></div>
}

function ArticleCard({ article, index, onOpen }: { article: Article; index: number; onOpen: (url: string) => void }) {
  const accent = categoryColors[article.category] || "#72f29a"
  return (
    <motion.div layout initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, y: -10 }} transition={{ duration: .35, delay: Math.min(index * .035, .24), ease: [0.22, 1, 0.36, 1] }} whileHover={{ y: -2 }}>
      <Card className="article-card" style={{ "--article-accent": accent } as React.CSSProperties}>
        <div className="article-score-rail"><span>{article.category}</span><strong>{article.score || 0}</strong><small>Relevance</small></div>
        <div className="article-body">
          <CardHeader>
            <div className="article-heading"><CardTitle>{article.title || "Untitled article"}</CardTitle><p><em>{article.source || "Unknown source"}</em><span>•</span><span>{article.published_display || "Date unavailable"}</span><span>•</span><span>Rank #{article.rank || index + 1}</span></p></div>
            <CardAction><Button variant="outline" onClick={() => onOpen(article.url || article.link || "")}><span>Open article</span><ArrowUpRight data-icon="inline-end" /></Button></CardAction>
          </CardHeader>
          <CardContent>
            <div className="article-sections">
              <ArticleSection title="Summary" text={article.summary || article.rss_summary} icon={BookOpenText} />
              <ArticleSection title="Why this matters" text={article.why_it_matters} icon={Lightbulb} />
              <ArticleSection title="Takeaways" text={article.practical_takeaway} icon={CheckCircle2} />
            </div>
            <div className="topic-row">{article.matched_topics?.slice(0, 6).map((topic) => <Badge key={topic} variant="outline">{topic}</Badge>)}</div>
          </CardContent>
        </div>
      </Card>
    </motion.div>
  )
}

function LoadingDashboard() {
  return <div className="loading-stack"><Skeleton className="h-16 w-full" /><Skeleton className="h-24 w-full" /><Skeleton className="h-40 w-full" /><Skeleton className="h-56 w-full" /></div>
}

export function App() {
  const [api, setApi] = useState<DashboardApi | null>(null)
  const [brief, setBrief] = useState<Brief | null>(null)
  const [dates, setDates] = useState<string[]>([])
  const [categories, setCategories] = useState<string[]>([])
  const [selected, setSelected] = useState<Set<string>>(new Set())
  const [query, setQuery] = useState("")
  const deferredQuery = useDeferredValue(query)
  const [sort, setSort] = useState("score-desc")
  const [busy, setBusy] = useState(true)
  const [status, setStatus] = useState("Loading local brief")

  useEffect(() => {
    let active = true
    getDashboardApi().then(async (bridge) => {
      const initial = await bridge.initial_state()
      if (!active) return
      setApi(bridge); setBrief(initial.brief); setDates(initial.dates); setCategories(initial.categories); setSelected(new Set(initial.categories)); setBusy(false); setStatus("Local brief ready")
    }).catch((error) => { setBusy(false); setStatus(`Unable to load: ${error}`) })
    return () => { active = false }
  }, [])

  const articles = useMemo(() => {
    const needle = deferredQuery.toLowerCase().trim()
    const filtered = (brief?.articles || []).filter((article) => {
      if (!selected.has(article.category)) return false
      if (!needle) return true
      return [article.title, article.source, article.category, article.summary, article.why_it_matters, article.practical_takeaway, ...(article.matched_topics || [])].join(" ").toLowerCase().includes(needle)
    })
    const sorters: Record<string, (a: Article, b: Article) => number> = {
      "score-desc": (a, b) => (b.score || 0) - (a.score || 0),
      "score-asc": (a, b) => (a.score || 0) - (b.score || 0),
      newest: (a, b) => String(b.published_at || "").localeCompare(String(a.published_at || "")),
      source: (a, b) => String(a.source || "").localeCompare(String(b.source || "")),
    }
    return filtered.sort(sorters[sort])
  }, [brief, deferredQuery, selected, sort])

  const loadBrief = async (day: string) => {
    if (!api) return
    setBusy(true); setStatus("Loading saved brief")
    try { setBrief(await api.load_brief(day)); setSelected(new Set(categories)); setStatus("Local brief ready") } finally { setBusy(false) }
  }
  const refresh = async () => {
    if (!api) return
    setBusy(true); setStatus("Refreshing feeds and scoring articles")
    try { const result = await api.refresh_today(); setBrief(result.brief); setDates(result.dates); setSelected(new Set(categories)); setStatus(`Updated ${result.brief.article_count || 0} articles`) } catch (error) { setStatus(`Refresh failed: ${error}`) } finally { setBusy(false) }
  }
  const toggleCategory = (category: string, checked: boolean) => setSelected((current) => { const next = new Set(current); if (checked) next.add(category); else next.delete(category); return next })

  return (
    <TooltipProvider>
      <div className="app-backdrop"><div className="aurora aurora-one" /><div className="aurora aurora-two" /><div className="noise" /></div>
      <ResizablePanelGroup orientation="horizontal" className="app-layout">
        <ResizablePanel defaultSize="17%" minSize="14%" maxSize="27%">
          <Sidebar api={api} brief={brief} dates={dates} categories={categories} selected={selected} sort={sort} busy={busy} status={status} onDate={loadBrief} onSort={setSort} onCategory={toggleCategory} onRefresh={refresh} />
        </ResizablePanel>
        <Tooltip><TooltipTrigger render={<ResizableHandle withHandle className="splitter" />} /><TooltipContent side="right">Drag to resize filters</TooltipContent></Tooltip>
        <ResizablePanel minSize="62%">
          <ScrollArea className="main-scroll">
            <main className="main-shell">
              <header className="command-bar"><Search /><Input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search topics, companies, or keywords" aria-label="Search topics, companies, or keywords" /><kbd>Ctrl K</kbd></header>
              {!brief ? <LoadingDashboard /> : <>
                <section className="brief-header"><div><h1><span>Good morning.</span> Brief for {formatDate(brief.date)}</h1><p>{formatCreated(brief.created_at)} · Saved locally · {brief.raw_candidate_count || brief.article_count || 0} candidates reviewed</p></div><div className="brief-actions"><span><i />Local brief</span><Button onClick={refresh} disabled={busy}><RefreshCw data-icon="inline-start" className={busy ? "spin" : ""} />Refresh</Button></div></section>
                <MetricStrip articles={articles} feedIssues={brief.feed_errors?.length || 0} />
                <OverviewRail articles={articles} />
                <section className="feed-heading"><div><h2>Intelligence feed</h2><Badge variant="secondary">{articles.length} articles</Badge></div><span>Ranked by relevance and practical impact</span></section>
                <section className="article-feed"><AnimatePresence mode="popLayout">{articles.map((article, index) => <ArticleCard key={article.id || `${article.title}-${index}`} article={article} index={index} onOpen={(url) => api?.open_article(url)} />)}</AnimatePresence>{!articles.length && <Card className="empty-state"><Bot /><h3>No matching intelligence</h3><p>Adjust your search or select another category.</p></Card>}</section>
              </>}
            </main>
          </ScrollArea>
        </ResizablePanel>
      </ResizablePanelGroup>
    </TooltipProvider>
  )
}
