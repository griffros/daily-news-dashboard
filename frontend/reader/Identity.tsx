import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Select,
  SelectTrigger,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectValue,
} from "@/components/ui/select";
import type { PointerEvent } from "react";

export const topics = [
  "AI",
  "Technology",
  "Economy",
  "Business",
  "Security",
  "Money",
];
const legacy: Record<string, string> = {
  "AI Models / Artificial Intelligence": "AI",
  "Economics & Policy": "Economy",
  "Personal Finance / Wealth Building": "Money",
};

export function Topic({ name }: { name: string }) {
  const topic = legacy[name] ?? name;
  return (
    <Badge variant="outline" className="topic" data-topic={topic}>
      {topic}
    </Badge>
  );
}

export function Brand({ home }: { home: () => void }) {
  function tilt(e: PointerEvent<HTMLButtonElement>) {
    if (
      e.pointerType !== "mouse" ||
      matchMedia("(prefers-reduced-motion: reduce)").matches
    )
      return;
    const el = e.currentTarget;
    const rect = el.getBoundingClientRect();
    el.style.setProperty(
      "--pitch",
      (0.5 - (e.clientY - rect.top) / rect.height) * 24 + "deg",
    );
    el.style.setProperty(
      "--yaw",
      ((e.clientX - rect.left) / rect.width - 0.5) * 32 + "deg",
    );
  }
  return (
    <button
      type="button"
      className="brand"
      aria-label="Daily Intelligence home"
      onClick={home}
      onPointerMove={tilt}
      onPointerLeave={(e) => {
        e.currentTarget.style.removeProperty("--pitch");
        e.currentTarget.style.removeProperty("--yaw");
      }}
    >
      <div className="brand-orbit" aria-hidden="true">
        <span />
        <span />
        <span />
      </div>
      <div className="wordmark">
        <strong>Daily</strong>
        <strong>Intelligence</strong>
      </div>
    </button>
  );
}

export function TopicNav({
  selected,
  choose,
}: {
  selected: string;
  choose: (topic: string) => void;
}) {
  return (
    <nav className="topic-nav" aria-label="Browse topics">
      <h3>Topics</h3>
      {topics.map((name) => (
        <Button
          key={name}
          data-topic={name}
          aria-pressed={selected === name}
          variant="ghost"
          onClick={() => choose(name)}
        >
          {name}
        </Button>
      ))}
    </nav>
  );
}

export function Choice({
  label,
  value,
  items,
  change,
}: {
  label: string;
  value: string;
  items: string[][];
  change: (value: string) => void;
}) {
  return (
    <Select
      value={value}
      onValueChange={(next) => {
        if (next !== null) change(next);
      }}
      items={items.map(([value, label]) => ({ value, label }))}
    >
      <SelectTrigger aria-label={label}>
        <SelectValue />
      </SelectTrigger>
      <SelectContent alignItemWithTrigger={false}>
        <SelectGroup>
          {items.map(([key, text]) => (
            <SelectItem key={key} value={key}>
              {text}
            </SelectItem>
          ))}
        </SelectGroup>
      </SelectContent>
    </Select>
  );
}
