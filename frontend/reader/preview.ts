import type { State, Story, Bridge } from "./schema";
const stories: Story[] = [
  [
    "Economy",
    "Central bank holds rates steady as inflation eases",
    "The committee kept its benchmark rate unchanged for a third meeting. Lower energy prices helped cool inflation, but rents continued to rise.",
    "Market Journal",
  ],
  [
    "AI",
    "A smaller language model can run on a laptop",
    "Researchers released a laptop-sized language model with benchmarks for six languages.",
    "Science Weekly",
  ],
  [
    "Technology",
    "New battery design cuts charging time in half",
    "Engineers tested the new battery over 500 charging cycles.",
    "The Dispatch",
  ],
  [
    "Security",
    "Hospitals move to passkeys after a series of breaches",
    "Staff at three hospitals began using security keys this week.",
    "The Dispatch",
  ],
  [
    "Business",
    "Freight costs fall as ports reopen",
    "Shipping operators restored services on five routes.",
    "Market Journal",
  ],
  [
    "Money",
    "Banks raise savings rates on one-year deposits",
    "The new rates apply to accounts opened this month.",
    "Money Review",
  ],
  [
    "Technology",
    "A second life for old solar panels",
    "A factory will recover glass from retired panels.",
    "The Dispatch",
  ],
  [
    "Economy",
    "Local hiring picks up in May",
    "Manufacturers added shifts last month.",
    "Market Journal",
  ],
].map(([topic, title, text, source], i) => {
  const article = {
    topic,
    title,
    text,
    source,
    id: String(i),
    published: new Date(Date.now() - 3600000 * i).toISOString(),
    kind: "Reporting",
    url: "https://example.org",
    ai: false,
    quality: 90,
    updated: "",
    fetched: "",
  };
  return {
    ...article,
    evidence:
      i === 0
        ? [
            article,
            {
              ...article,
              id: "secondary",
              source: "Economic Review",
              text: "The next vote is scheduled for June.",
            },
          ]
        : [article],
    change: i === 4 ? "Five routes have reopened." : "",
    score: 72,
    reason: "Preview",
    origins: i === 0 ? 2 : 1,
  };
});
const state: State = JSON.parse(localStorage.getItem("demo") || "null") ?? {
  edition: {
    day: new Date().toISOString().slice(0, 10),
    created: new Date().toISOString(),
    stories: stories.slice(0, 6),
    explore: stories.slice(6),
  },
  dates: ["2026-01-01"],
  saved: [],
  read: [],
  settings: {
    dark: false,
    target: 8,
    followed: [],
    useful: [],
    less: [],
    duplicates: [],
    disabled: [],
    weights: {},
    ai: false,
    budget: 1,
    model: "gpt-5-nano",
  },
  sources: [],
  health: [],
  checked: new Date().toISOString(),
  message: "",
  stale: false,
  usage: { provider: "Local", model: "", spent: 0, remaining: 1 },
};
function snapshot() {
  localStorage.setItem("demo", JSON.stringify(state));
  return structuredClone(state);
}
export const preview: Bridge = {
  state: async () => snapshot(),
  refresh: async () => snapshot(),
  configure: async (settings) => {
    state.settings = settings;
    return snapshot();
  },
  mark: async (id, key, v) => {
    if (key === "saved")
      state.saved = v
        ? stories.filter((x) => x.id === id).concat(state.saved)
        : state.saved.filter((x) => x.id !== id);
    else
      state.read = v ? [...state.read, id] : state.read.filter((x) => x !== id);
    return snapshot();
  },
  original: async () => false,
};
