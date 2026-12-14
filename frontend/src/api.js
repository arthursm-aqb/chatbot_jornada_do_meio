const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

async function request(path, { method = "GET", body, token } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (token) {
    headers.Authorization = `Token ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const firstFieldError =
      typeof data === "object" && data !== null
        ? Object.values(data).flat()[0]
        : null;
    const message = data.detail || firstFieldError || `Erro HTTP ${response.status}`;
    throw new Error(typeof message === "string" ? message : "Erro na requisição.");
  }
  return data;
}

export const api = {
  register: (payload) => request("/auth/register/", { method: "POST", body: payload }),
  login: (payload) => request("/auth/login/", { method: "POST", body: payload }),
  me: (token) => request("/auth/me/", { token }),
  queueStatus: () => request("/queue/status/"),
  listJobs: (token) => request("/jobs/", { token }),
  createJob: (token, payload) => request("/jobs/", { method: "POST", body: payload, token }),
};
