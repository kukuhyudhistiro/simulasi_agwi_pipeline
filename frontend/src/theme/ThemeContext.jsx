import { createContext, useContext, useEffect, useMemo, useState } from 'react'

// Light / dark colour theme. The first visit follows the system setting
// (prefers-color-scheme); a choice made with the toggle is kept in localStorage.
// The theme is set as <html data-theme="…">, and app.css swaps its colour
// variables on it. Map canvases keep their colormaps (values are data, not UI).
const ThemeCtx = createContext(null)

const initial = () => {
  const saved = localStorage.getItem('theme')
  if (saved === 'light' || saved === 'dark') return saved
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export function ThemeProvider({ children }) {
  const [theme, setThemeState] = useState(initial)
  useEffect(() => {
    document.documentElement.dataset.theme = theme
    document.documentElement.style.colorScheme = theme
  }, [theme])
  const value = useMemo(() => ({
    theme,
    setTheme: (t) => { localStorage.setItem('theme', t); setThemeState(t) },
  }), [theme])
  return <ThemeCtx.Provider value={value}>{children}</ThemeCtx.Provider>
}

export const useTheme = () => useContext(ThemeCtx)
