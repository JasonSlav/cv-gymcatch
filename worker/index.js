const DEFAULT_TIMEOUT_MS = 30_000;
const ANALYZE_TIMEOUT_MS = 180_000;

function corsHeaders(env) {
  return {
    "Access-Control-Allow-Origin": env.ALLOWED_ORIGIN ?? "",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, X-App-Token",
    "Access-Control-Expose-Headers": "Content-Disposition, Content-Length",
    "Access-Control-Max-Age": "86400",
  };
}

function jsonError(env, status, error, errorKey) {
  return new Response(JSON.stringify({ error, error_key: errorKey }), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      ...corsHeaders(env),
    },
  });
}

function targetUrl(env, requestUrl) {
  const incoming = new URL(requestUrl);
  const base = (env.HF_BASE_URL ?? "").replace(/\/+$/, "");
  return `${base}${incoming.pathname}${incoming.search}`;
}

export default {
  async fetch(request, env) {
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders(env) });
    }

    if (!env.HF_BASE_URL) {
      return jsonError(env, 500, "HF_BASE_URL belum diset.", "config_error");
    }
    if (!env.HF_TOKEN) {
      return jsonError(env, 500, "HF_TOKEN belum diset.", "config_error");
    }

    const url = new URL(request.url);
    const timeoutMs =
      url.pathname === "/api/analyze" ? ANALYZE_TIMEOUT_MS : DEFAULT_TIMEOUT_MS;

    const headers = new Headers(request.headers);
    headers.delete("X-HF-Authorization");
    headers.set("Authorization", `Bearer ${env.HF_TOKEN}`);
    headers.set("X-HF-Authorization", `Bearer ${env.HF_TOKEN}`);
    headers.delete("Host");

    const appToken = request.headers.get("X-App-Token");
    if (appToken) {
      headers.set("X-App-Token", appToken);
    } else {
      headers.delete("X-App-Token");
    }

    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), timeoutMs);

    try {
      const response = await fetch(targetUrl(env, request.url), {
        method: request.method,
        headers,
        body: request.body,
        redirect: "follow",
        signal: controller.signal,
      });

      const responseHeaders = new Headers(response.headers);
      for (const [key, value] of Object.entries(corsHeaders(env))) {
        responseHeaders.set(key, value);
      }

      return new Response(response.body, {
        status: response.status,
        statusText: response.statusText,
        headers: responseHeaders,
      });
    } catch (error) {
      if (error instanceof Error && error.name === "AbortError") {
        return jsonError(
          env,
          504,
          `Upstream timeout setelah ${timeoutMs / 1000} detik.`,
          "upstream_timeout",
        );
      }
      return jsonError(env, 502, "Gagal menghubungi HF Space.", "upstream_error");
    } finally {
      clearTimeout(timer);
    }
  },
};
