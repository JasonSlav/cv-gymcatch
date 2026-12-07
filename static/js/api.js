(function () {
  "use strict";

  const RAW_BASE = typeof window.__GC_API_BASE__ === "string"
    ? window.__GC_API_BASE__.trim() : "";
  const API_BASE = RAW_BASE.replace(/\/+$/, "");
  const TOKEN_KEY = "gc_jwt";

  function isStaticMode() {
    return API_BASE.length > 0;
  }

  function getToken() {
    try {
      return localStorage.getItem(TOKEN_KEY) || "";
    } catch (_) {
      return "";
    }
  }

  function setToken(token) {
    const value = (token || "").trim();
    try {
      if (value) localStorage.setItem(TOKEN_KEY, value);
      else localStorage.removeItem(TOKEN_KEY);
    } catch (_) { /* storage unavailable */ }
    document.dispatchEvent(new CustomEvent("gc:authchange", {
      detail: { authenticated: Boolean(value) }
    }));
  }

  function clearToken() {
    setToken("");
  }

  function isRelativePath(path) {
    return typeof path === "string"
      && path.startsWith("/")
      && !path.startsWith("//");
  }

  function endpoint(path) {
    if (/^https?:\/\//i.test(path)) return path;
    return API_BASE + (path.startsWith("/") ? path : "/" + path);
  }

  function authHeaders(extra) {
    const headers = new Headers(extra || {});
    const token = getToken();
    if (token) headers.set("X-App-Token", "Bearer " + token);
    return headers;
  }

  function onUnauthorized() {
    clearToken();
    if (window.location.pathname !== "/login") {
      window.location.assign("/login");
    }
  }

  function makeError(response, data) {
    const error = new Error(
      (data && data.error) || ("HTTP " + response.status)
    );
    error.status = response.status;
    error.key = data && data.error_key;
    error.payload = data;
    return error;
  }

  async function readPayload(response) {
    const contentType = response.headers.get("content-type") || "";
    if (contentType.includes("application/json")) {
      try {
        return await response.json();
      } catch (_) {
        return null;
      }
    }
    try {
      return await response.text();
    } catch (_) {
      return null;
    }
  }

  async function request(path, options) {
    const settings = options || {};
    const auth = settings.auth !== false;
    const headers = authHeaders(settings.headers);
    let body = settings.body;
    if (body && !(body instanceof FormData) && typeof body !== "string") {
      headers.set("Content-Type", "application/json");
      body = JSON.stringify(body);
    }
    let response;
    try {
      response = await fetch(endpoint(path), {
        method: settings.method || "GET",
        headers,
        body,
        signal: settings.signal,
        cache: settings.cache
      });
    } catch (error) {
      error.key = error && error.key ? error.key : "network_error";
      error.status = error && error.status ? error.status : 0;
      throw error;
    }
    const data = await readPayload(response);
    if (!response.ok) {
      const error = makeError(response, data);
      if (auth && response.status === 401) onUnauthorized();
      throw error;
    }
    return data;
  }

  function json(path, method, payload, options) {
    const settings = options || {};
    return request(path, {
      method,
      body: payload,
      auth: settings.auth,
      headers: settings.headers,
      signal: settings.signal
    });
  }

  function register(payload) {
    return json("/api/register", "POST", payload, { auth: false });
  }

  async function login(payload) {
    const data = await json("/api/login", "POST", payload, { auth: false });
    if (data && data.token) setToken(data.token);
    return data;
  }

  function logout() {
    clearToken();
  }

  function me() {
    return request("/api/me");
  }

  function updateProfile(payload) {
    return json("/api/profile", "POST", payload);
  }

  function forgotPassword(email) {
    return json("/api/forgot-password", "POST", { email }, { auth: false });
  }

  function resetPassword(payload) {
    return json("/api/reset-password", "POST", payload, { auth: false });
  }

  function history() {
    return request("/api/history");
  }

  function result(jobId) {
    return request("/api/result/" + encodeURIComponent(jobId));
  }

  function rename(jobId, videoName) {
    return json(
      "/api/rename/" + encodeURIComponent(jobId),
      "POST",
      { video_name: videoName }
    );
  }

  function deleteAnalysis(jobId) {
    return json("/api/delete/" + encodeURIComponent(jobId), "POST", null);
  }

  function analyzeVideo(file, movementType, options) {
    const handlers = options || {};
    return new Promise((resolve, reject) => {
      const form = new FormData();
      form.append("video", file);
      form.append("movement_type", movementType || "squat_standard");

      const xhr = new XMLHttpRequest();
      xhr.open("POST", endpoint("/api/analyze"));
      xhr.timeout = 240000;
      const token = getToken();
      if (token) xhr.setRequestHeader("X-App-Token", "Bearer " + token);

      xhr.upload.onprogress = function (event) {
        if (event.lengthComputable && typeof handlers.onUploadProgress === "function") {
          handlers.onUploadProgress(event.loaded, event.total);
        }
      };
      xhr.upload.onload = function () {
        if (typeof handlers.onUploadComplete === "function") {
          handlers.onUploadComplete();
        }
      };

      xhr.onload = function () {
        let data = null;
        try {
          data = JSON.parse(xhr.responseText || "null");
        } catch (_) {
          data = null;
        }
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(data);
          return;
        }
        const error = new Error(
          (data && data.error) || ("HTTP " + xhr.status)
        );
        error.status = xhr.status;
        error.key = data && data.error_key;
        error.payload = data;
        if (xhr.status === 401) onUnauthorized();
        reject(error);
      };
      xhr.onerror = function () {
        const error = new Error("Network error");
        error.status = 0;
        error.key = "network_error";
        reject(error);
      };
      xhr.ontimeout = function () {
        const error = new Error("Request timeout");
        error.status = 0;
        error.key = "upstream_timeout";
        reject(error);
      };
      xhr.onabort = function () {
        const error = new Error("Request aborted");
        error.status = 0;
        error.key = "request_aborted";
        reject(error);
      };
      xhr.send(form);
    });
  }

  async function fetchBlob(path) {
    let response;
    try {
      response = await fetch(endpoint(path), {
        method: "GET",
        headers: authHeaders()
      });
    } catch (error) {
      error.key = error && error.key ? error.key : "network_error";
      error.status = error && error.status ? error.status : 0;
      throw error;
    }
    if (!response.ok) {
      const data = await readPayload(response);
      const error = makeError(response, data);
      if (response.status === 401) onUnauthorized();
      throw error;
    }
    return response.blob();
  }

  window.GCApi = Object.freeze({
    baseUrl: API_BASE,
    isStaticMode,
    isRelativePath,
    hasToken: function () { return Boolean(getToken()); },
    getToken,
    setToken,
    clearToken,
    register,
    login,
    logout,
    me,
    updateProfile,
    forgotPassword,
    resetPassword,
    history,
    result,
    rename,
    deleteAnalysis,
    analyzeVideo,
    fetchBlob
  });
})();
