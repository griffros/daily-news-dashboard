export type ScoreBreakdown = {
  source_quality?: number
  recency?: number
  keyword_relevance?: number
  practical_significance?: number
}

export type Article = {
  id?: string
  title: string
  source: string
  category: string
  url?: string
  link?: string
  published_at?: string
  published_display?: string
  summary?: string
  rss_summary?: string
  why_it_matters?: string
  practical_takeaway?: string
  score?: number
  rank?: number
  matched_topics?: string[]
  score_breakdown?: ScoreBreakdown
}

export type Brief = {
  date: string
  created_at?: string
  article_count?: number
  source_count?: number
  raw_candidate_count?: number
  feed_errors?: unknown[]
  articles: Article[]
}

export type InitialState = {
  dates: string[]
  categories: string[]
  brief: Brief
}

export type RefreshResult = {
  dates: string[]
  brief: Brief
}

export type DashboardApi = {
  initial_state: () => Promise<InitialState>
  load_brief: (day: string) => Promise<Brief>
  refresh_today: () => Promise<RefreshResult>
  open_article: (url: string) => Promise<boolean>
  open_data_folder: () => Promise<boolean>
}

declare global {
  interface Window {
    pywebview?: { api: DashboardApi }
  }
}
