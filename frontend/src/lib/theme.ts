// Shared by the app and the Keycloak login theme (keycloak-theme/src/lib/theme.ts): keep identical.
export type Theme = "light" | "dark" | "system"

// Must match the inline script in index.html that applies the theme before first paint.
export const THEME_STORAGE_KEY = "lexworkspace-theme"

export function readStoredTheme(): Theme {
  try {
    const stored = localStorage.getItem(THEME_STORAGE_KEY)
    if (stored === "light" || stored === "dark" || stored === "system") return stored
  } catch {
    // Storage blocked (private mode, policies): fall back to following the OS.
  }
  return "system"
}
