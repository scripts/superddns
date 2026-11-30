function updateColorSchemeMeta(isDark) {
  const meta = document.querySelector('meta[name="color-scheme"]');
  if (meta) {
    meta.setAttribute('content', isDark ? 'dark' : 'light');
  }
}

// The UI ships with a single light theme; drop any preference left by older builds.
function applyLightTheme() {
  document.documentElement.removeAttribute("data-theme");
  try {
    localStorage.removeItem("theme");
  } catch (e) { /* storage may be unavailable, ignore */ }
  updateColorSchemeMeta(false);
}

applyLightTheme();
