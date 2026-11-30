"use client";

import { useSyncExternalStore } from "react";

type Theme = "light" | "dark";

// The current theme lives on <html class="dark">. Subscribing to class changes keeps
// every component that reads it (the switch and the chart) in sync.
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

function applyTheme(theme: Theme) {
  document.documentElement.classList.toggle("dark", theme === "dark");
  try {
    localStorage.setItem("theme", theme);
  } catch {
    // storage can be blocked; the theme still changes for this visit
  }
}

function setThemeSmoothly(theme: Theme) {
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduceMotion) {
    applyTheme(theme);
    return;
  }
  // Browsers with the View Transitions API cross-fade the whole page, chart included.
  if (document.startViewTransition) {
    document.startViewTransition(async () => {
      applyTheme(theme);
      // Let React re-render the chart colors before the new state is captured.
      // (requestAnimationFrame cannot be used here: rendering is paused during the update.)
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
    return;
  }
  // Fallback: animate colors with CSS for a moment, then remove the class so hover
  // effects keep their normal speed.
  const root = document.documentElement;
  root.classList.add("theme-transition");
  applyTheme(theme);
  window.setTimeout(() => root.classList.remove("theme-transition"), 400);
}

function SunIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="h-3.5 w-3.5" aria-hidden="true">
      <circle cx="12" cy="12" r="4" />
      <path
        strokeLinecap="round"
        d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"
      />
    </svg>
  );
}

function MoonIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="h-3.5 w-3.5" aria-hidden="true">
      <path strokeLinecap="round" strokeLinejoin="round" d="M21 12.79A9 9 0 1 1 11.21 3a7 7 0 0 0 9.79 9.79z" />
    </svg>
  );
}

export function ThemeToggle() {
  const dark = useTheme() === "dark";

  return (
    <button
      type="button"
      role="switch"
      aria-checked={dark}
      aria-label="Dark mode"
      title={dark ? "Switch to light mode" : "Switch to dark mode"}
      onClick={() => setThemeSmoothly(dark ? "light" : "dark")}
      className="relative inline-flex h-8 w-14 shrink-0 items-center rounded-full border border-line-strong bg-surface-muted transition-colors duration-300 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
    >
      {/* Faint icons on the track show where each mode is. */}
      <span className="pointer-events-none absolute left-2 text-subtle">
        <SunIcon />
      </span>
      <span className="pointer-events-none absolute right-2 text-subtle">
        <MoonIcon />
      </span>
      {/* The knob slides to the active side and shows the active icon. */}
      <span
        className={`relative z-10 flex h-6 w-6 items-center justify-center rounded-full bg-surface shadow-sm ring-1 ring-line-strong transition-transform duration-300 ease-out ${
          dark ? "translate-x-7 text-indigo-300" : "translate-x-1 text-amber-500"
        }`}
      >
        {dark ? <MoonIcon /> : <SunIcon />}
      </span>
    </button>
  );
}
