import { createContext, useContext, useEffect, useState } from "react";

// Validated categorical palette slots 1-4 (dataviz reference), stepped separately for each surface.
const PALETTES = {
  dark: {
    series: ["#338ced", "#e76624", "#00a888", "#d28e05"],
    grid: "#243244", tick: "#94a3b8", cursor: "rgba(148,163,184,0.12)",
    tooltip: { background: "#111a27", border: "1px solid #2a3a50", borderRadius: 10, color: "#e2e8f0" },
    budget: "#f87171", warn: "#fbbf24",
  },
  light: {
    series: ["#257de0", "#f47230", "#00b894", "#f2a600"],
    grid: "#e5e9f0", tick: "#52606d", cursor: "rgba(15,23,42,0.05)",
    tooltip: { background: "#ffffff", border: "1px solid #d9e0e8", borderRadius: 10, color: "#0f172a" },
    budget: "#c53030", warn: "#b7791f",
  },
};

const ThemeContext = createContext({ theme: "dark", toggle: () => {}, chart: PALETTES.dark });

export function ThemeProvider({ children }) {
  const [theme, setTheme] = useState(() => {
    try { return localStorage.getItem("pf-theme") || "dark"; } catch { return "dark"; }
  });
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem("pf-theme", theme); } catch { /* storage unavailable */ }
  }, [theme]);
  const toggle = () => setTheme((t) => (t === "dark" ? "light" : "dark"));
  return <ThemeContext.Provider value={{ theme, toggle, chart: PALETTES[theme] }}>{children}</ThemeContext.Provider>;
}

export const useTheme = () => useContext(ThemeContext);

export function ThemeToggle({ className = "btn sm" }) {
  const { theme, toggle } = useTheme();
  return (
    <button type="button" className={className} onClick={toggle} aria-label="Toggle colour theme" title="Toggle light / dark theme">
      {theme === "dark" ? "☀ Light" : "☾ Dark"}
    </button>
  );
}
