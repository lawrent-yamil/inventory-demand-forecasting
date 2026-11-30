"use client";

import { useSyncExternalStore } from "react";

type Theme = "light" | "dark";

// The current theme lives on <html class="dark">. Subscribing to class changes keeps
// every component that reads it (the toggle and the chart) in sync.
function subscribe(callback: () => void) {
  const observer = new MutationObserver(callback);
  observer.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
  return () => observer.disconnect();
}

export function useTheme(): Theme {
  return useSyncExternalStore(
    subscribe,
    () => (document.documentElement.classList.contains("dark") ? "dark" : "light"),
    () => "light",
  );
}

export function ThemeToggle() {
  const theme = useTheme();
  const next: Theme = theme === "dark" ? "light" : "dark";

  function toggle() {
    document.documentElement.classList.toggle("dark", next === "dark");
    try {
      localStorage.setItem("theme", next);
    } catch {
      // storage can be blocked; the theme still changes for this visit
    }
  }

  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={`Switch to ${next} mode`}
      className="rounded-md border border-line px-3 py-1.5 text-sm text-muted hover:text-foreground"
    >
      {theme === "dark" ? "Light mode" : "Dark mode"}
    </button>
  );
}
