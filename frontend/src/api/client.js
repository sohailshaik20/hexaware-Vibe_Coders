import axios from "axios";

// In development Vite proxies /api to the FastAPI backend (see vite.config.js).
// Set VITE_API_BASE_URL to call a different backend directly.
const api = axios.create({ baseURL: import.meta.env.VITE_API_BASE_URL || "", timeout: 180000 });

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

api.interceptors.response.use(
  (r) => r,
  (error) => {
    if (error.response?.status === 401 && !error.config.url.includes("/auth/login")) {
      localStorage.removeItem("token");
      localStorage.removeItem("user");
      if (window.location.pathname !== "/login") window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);

export function errorMessage(err) {
  if (!err) return "";
  if (err.response) {
    const d = err.response.data?.detail;
    if (typeof d === "string") return d;
    if (Array.isArray(d)) return d.map((x) => `${x.loc?.slice(1).join(".")}: ${x.msg}`).join("; ");
    return `Request failed (${err.response.status})`;
  }
  if (err.code === "ECONNABORTED") return "The request timed out.";
  return "Cannot reach the backend. Is the FastAPI server running on port 8000?";
}

export async function downloadExcel(challengeId) {
  const r = await api.get("/api/admin/export/excel", {
    params: challengeId ? { challenge_id: challengeId } : {},
    responseType: "blob",
  });
  const cd = r.headers["content-disposition"] || "";
  const name = (cd.match(/filename="?([^"]+)"?/) || [])[1] || "scorecards.xlsx";
  const url = URL.createObjectURL(r.data);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
  return name;
}

export default api;
