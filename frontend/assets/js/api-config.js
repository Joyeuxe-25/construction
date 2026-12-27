/* Set window.SMART_CONSTRUCTION_API_URL before this file for hosted deployments. */
(() => {
  // For a deployed site, set this to the HTTPS origin/path of Django's /api/v1/ endpoint.
  const PRODUCTION_API_BASE_URL = "";
  const injected = String(window.SMART_CONSTRUCTION_API_URL || "").trim();
  const isLocal = ["localhost", "127.0.0.1", "::1"].includes(location.hostname);
  const base = injected || PRODUCTION_API_BASE_URL || (isLocal ? "http://127.0.0.1:8000/api/v1/" : "");
  window.ApiConfig = Object.freeze({ baseUrl: base ? `${base.replace(/\/+$/, "")}/` : "" });
})();
