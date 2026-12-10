import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { DEFAULT_THEME, THEME_STORAGE_KEY, isValidTheme } from './themes.js';

const ThemeContext = createContext(null);

function readSavedTheme() {
  try {
    const saved = localStorage.getItem(THEME_STORAGE_KEY);
    return isValidTheme(saved) ? saved : DEFAULT_THEME; // fall back to Modern Dark
  } catch {
    return DEFAULT_THEME; // storage can be blocked (private mode)
  }
}

export function ThemeProvider({ children }) {
  const [theme, setThemeState] = useState(readSavedTheme);

  // Apply immediately and keep the page attribute in sync. index.html already set it before
  // React loaded, which avoids a flash of the wrong theme on startup.
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
  }, [theme]);

  const setTheme = useCallback((id) => {
    if (!isValidTheme(id)) return;
    setThemeState(id);
    try {
      localStorage.setItem(THEME_STORAGE_KEY, id); // persist the choice
    } catch {
      /* ignore: the theme still changes for this visit */
    }
  }, []);

  const value = useMemo(() => ({ theme, setTheme }), [theme, setTheme]);
  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
  const ctx = useContext(ThemeContext);
  if (!ctx) throw new Error('useTheme must be used inside <ThemeProvider>');
  return ctx;
}
