export type Article = {
  id: string;
  title: string;
  text: string;
  url: string;
  source: string;
  topic: string;
  published: string;
  updated: string;
  fetched: string;
  kind: string;
  quality: number;
  ai: boolean;
};
export type Story = Pick<
  Article,
  "id" | "title" | "text" | "topic" | "source" | "published" | "kind"
> & {
  change: string;
  score: number;
  reason: string;
  origins: number;
  evidence: Article[];
  brief?: string;
  citations?: string[];
  day?: string;
};
export type Settings = {
  dark: boolean;
  target: number;
  followed: string[];
  useful: string[];
  less: string[];
  duplicates: string[];
  disabled: string[];
  weights: Record<string, number>;
  ai: boolean;
  budget: number;
  model: string;
};
export type Edition = {
  day: string;
  created: string;
  stories: Story[];
  explore: Story[];
};
export type State = {
  edition: Edition;
  dates: string[];
  saved: Story[];
  read: string[];
  settings: Settings;
  message: string;
  checked: string;
  stale: boolean;
  sources: {
    id: string;
    name: string;
    enabled: boolean;
    topic: string;
    url: string;
  }[];
  health: {
    id: string;
    name: string;
    status: string;
    count: number;
    lastSuccess: string;
  }[];
  usage: { provider: string; spent: number; remaining: number; model: string };
};
export interface Bridge {
  search?(text: string): Promise<Story[]>;
  state(day?: string): Promise<State>;
  refresh(): Promise<State>;
  configure(settings: Settings): Promise<State>;
  mark(
    id: string,
    action: "saved" | "read",
    value: boolean,
    day: string,
  ): Promise<State>;
  original(id: string): Promise<boolean>;
}
declare global {
  interface Window {
    pywebview?: { api: Bridge };
  }
}
