import type {
  ClearJobsResponse,
  CreateJobRequest,
  CreateJobResponse,
  Job,
} from "../types/api";

const API_BASE = "/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.detail ?? `HTTP ${response.status}`);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return response.json() as Promise<T>;
}

export const api = {
  createJobs: (data: CreateJobRequest) =>
    request<CreateJobResponse>("/jobs", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  listJobs: () => request<Job[]>("/jobs"),

  cancelJob: (id: string) =>
    request<{ ok: boolean }>(`/jobs/${id}`, { method: "DELETE" }),

  clearFinished: () =>
    request<ClearJobsResponse>("/jobs/clear", { method: "POST" }),

  retryJob: (id: string) =>
    request<{ id: string }>(`/jobs/${id}/retry`, { method: "POST" }),
};
