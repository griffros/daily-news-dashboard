import type { DashboardApi, InitialState } from "./types"

const previewCategories = [
  "AI Models / Artificial Intelligence",
  "Technology",
  "Economics & Policy",
  "Personal Finance / Wealth Building",
]

function previewApi(): DashboardApi {
  const load = async () => fetch("/__preview/brief").then((response) => response.json())
  return {
    initial_state: async (): Promise<InitialState> => {
      const brief = await load()
      return { dates: [brief.date], categories: previewCategories, brief }
    },
    load_brief: load,
    refresh_today: async () => {
      const brief = await load()
      return { dates: [brief.date], brief }
    },
    open_article: async () => true,
    open_data_folder: async () => true,
  }
}

export async function getDashboardApi(): Promise<DashboardApi> {
  if (window.pywebview?.api) return window.pywebview.api
  if (location.protocol.startsWith("http")) return previewApi()
  return new Promise((resolve) => {
    window.addEventListener("pywebviewready", () => resolve(window.pywebview!.api), { once: true })
  })
}
