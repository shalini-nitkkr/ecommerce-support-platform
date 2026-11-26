import axios, { AxiosError } from "axios";

const TOKEN_KEY = "support_token";

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t: string) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL ?? "", timeout: 30000 });

api.interceptors.request.use((config) => {
  const token = tokenStore.get();
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// An expired/invalid token anywhere sends the person back to the right login page.
api.interceptors.response.use(
  (r) => r,
  (error: AxiosError<{ error?: { code?: string } }>) => {
    const code = error.response?.data?.error?.code;
    if (error.response?.status === 401 && (code === "INVALID_TOKEN" || code === "NOT_AUTHENTICATED")) {
      const staff = window.location.pathname.startsWith("/admin");
      tokenStore.clear();
      window.location.assign(staff ? "/admin/login" : "/login");
    }
    return Promise.reject(error);
  },
);

export interface ApiProblem { message: string; code?: string; fields: Record<string, string> }

/** Turns any thrown value into a message that is safe and useful to show in the UI. */
export function toProblem(err: unknown): ApiProblem {
  const e = err as AxiosError<{ error?: { code?: string; message?: string; details?: { field: string; message: string }[] } }>;
  if (e?.isAxiosError) {
    if (!e.response) return { message: "Can't reach the server. Check your connection and try again.", fields: {} };
    const body = e.response.data?.error;
    const fields: Record<string, string> = {};
    body?.details?.forEach((d) => { fields[d.field] = d.message; });
    return { message: body?.message ?? "Something went wrong. Please try again.", code: body?.code, fields };
  }
  return { message: "Something went wrong. Please try again.", fields: {} };
}
