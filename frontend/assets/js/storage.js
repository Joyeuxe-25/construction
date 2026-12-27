/* Only harmless interface preferences belong in browser storage. Business data is fetched from Django. */
window.UiPreferences = Object.freeze({
  get(key, fallback = null) { try { const value = localStorage.getItem(`smartConstruction.ui.${key}`); return value === null ? fallback : JSON.parse(value); } catch { return fallback; } },
  set(key, value) { localStorage.setItem(`smartConstruction.ui.${key}`, JSON.stringify(value)); }
});
