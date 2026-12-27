(() => {
  const ACCESS_KEY = "smartConstruction.access";
  const REFRESH_KEY = "smartConstruction.refresh";
  let refreshPromise;

  class ApiError extends Error {
    constructor(message, status = 0, data = null) {
      super(message); this.name = "ApiError"; this.status = status; this.data = data;
    }
  }
  const token = () => sessionStorage.getItem(ACCESS_KEY);
  const refreshToken = () => sessionStorage.getItem(REFRESH_KEY);
  const saveTokens = data => {
    if (data.access) sessionStorage.setItem(ACCESS_KEY, data.access);
    if (data.refresh) sessionStorage.setItem(REFRESH_KEY, data.refresh);
  };
  const clear = () => { sessionStorage.removeItem(ACCESS_KEY); sessionStorage.removeItem(REFRESH_KEY); };
  const configured = () => {
    if (!ApiConfig.baseUrl) throw new ApiError("API address is not configured. Set SMART_CONSTRUCTION_API_URL to the deployed HTTPS API URL.");
    return ApiConfig.baseUrl;
  };
  function messageFor(data, fallback) {
    if (!data) return fallback;
    if (typeof data === "string") return data;
    if (data.detail) return String(data.detail);
    return Object.entries(data).map(([key, value]) => `${key}: ${Array.isArray(value) ? value.join(" ") : typeof value === "object" ? messageFor(value, "Invalid value") : value}`).join(" · ") || fallback;
  }
  async function refresh() {
    if (!refreshToken()) return false;
    if (!refreshPromise) refreshPromise = fetch(`${configured()}accounts/token/refresh/`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ refresh: refreshToken() })
    }).then(async response => {
      const data = await response.json().catch(() => ({}));
      if (!response.ok || !data.access) { clear(); return false; }
      saveTokens(data); return true;
    }).catch(() => false).finally(() => { refreshPromise = null; });
    return refreshPromise;
  }
  async function request(path, options = {}, retried = false) {
    const url = new URL(String(path).replace(/^\/+/, ""), configured());
    if (options.params) Object.entries(options.params).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== "") url.searchParams.set(key, value);
    });
    const headers = new Headers(options.headers || {});
    const bodyIsForm = options.body instanceof FormData;
    if (options.body !== undefined && !bodyIsForm && !(options.body instanceof Blob)) headers.set("Content-Type", "application/json");
    if (options.auth !== false && token()) headers.set("Authorization", `Bearer ${token()}`);
    let response;
    try { response = await fetch(url, { ...options, headers, body: options.body === undefined || bodyIsForm || options.body instanceof Blob ? options.body : JSON.stringify(options.body) }); }
    catch (error) { throw new ApiError(`Could not reach the Django API. ${error.message}`); }
    if (response.status === 401 && options.auth !== false && !retried && !/accounts\/(login|token\/refresh|register)/.test(path)) {
      if (await refresh()) return request(path, options, true);
      clear(); window.dispatchEvent(new CustomEvent("sc:auth-expired"));
    }
    const contentType = response.headers.get("content-type") || "";
    const data = response.status === 204 ? null : contentType.includes("json") ? await response.json().catch(() => null) : await response.text().catch(() => "");
    if (!response.ok) throw new ApiError(messageFor(data, `Request failed (${response.status}).`), response.status, data);
    return { data, response };
  }
  async function all(path, params = {}) {
    let page = 1; const results = [];
    while (true) {
      const { data } = await request(path, { params: { ...params, page } });
      if (Array.isArray(data)) return data;
      results.push(...(data?.results || []));
      if (!data?.next) return results;
      page += 1;
    }
  }
  function filename(response, fallback) {
    const disposition = response.headers.get("content-disposition") || "";
    const match = disposition.match(/filename\*?=(?:UTF-8''|\")?([^\";]+)/i);
    return match ? decodeURIComponent(match[1].replace(/\"/g, "")) : fallback;
  }
  async function download(path, params = {}, fallback = "smart-construction-report", retried = false) {
    const url = new URL(String(path).replace(/^\/+/, ""), configured());
    Object.entries(params).forEach(([key, value]) => { if (value !== undefined && value !== null && value !== "") url.searchParams.set(key, value); });
    const headers = token() ? { Authorization: `Bearer ${token()}` } : {};
    let response;
    try { response = await fetch(url, { headers }); } catch (error) { throw new ApiError(`Could not reach the Django API. ${error.message}`); }
    if (response.status === 401 && !retried && await refresh()) return download(path, params, fallback, true);
    if (!response.ok) { const data = await response.json().catch(() => null); if (response.status === 401) { clear(); window.dispatchEvent(new CustomEvent("sc:auth-expired")); } throw new ApiError(messageFor(data, `Download failed (${response.status}).`), response.status, data); }
    const blob = await response.blob(); const name = filename(response, fallback); const link = document.createElement("a"); link.href = URL.createObjectURL(blob); link.download = name; link.click(); setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }
  window.Api = Object.freeze({ ApiError, request, all, download, token, refreshToken, saveTokens, clear, refresh, get: (p, params) => request(p, { params }).then(r => r.data), post: (p, body, options = {}) => request(p, { ...options, method: "POST", body }).then(r => r.data), patch: (p, body) => request(p, { method: "PATCH", body }).then(r => r.data), put: (p, body) => request(p, { method: "PUT", body }).then(r => r.data), delete: p => request(p, { method: "DELETE" }).then(r => r.data) });
})();
