import type { DashboardResponse, RiskResult, Scenario, TransactionRequest, User } from "../types/contracts";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...(options?.headers ?? {}) },
    ...options,
  });
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export async function login(email: string): Promise<{ user: User; token: string }> {
  return request("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export async function dashboard(userId: string): Promise<DashboardResponse> {
  return request(`/dashboard/${userId}`);
}

export async function scenarios(): Promise<{ scenarios: Scenario[] }> {
  return request("/demo/scenarios");
}

export async function assessTransfer(payload: TransactionRequest): Promise<RiskResult> {
  return request("/transactions/assess", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function createOtp(transactionId: string): Promise<{ transaction_id: string; code_hint: string }> {
  return request(`/otp/challenge/${transactionId}`, { method: "POST" });
}

export async function verifyOtp(transactionId: string, otpCode: string): Promise<{ verified: boolean; message: string }> {
  return request("/otp/verify", {
    method: "POST",
    body: JSON.stringify({ transaction_id: transactionId, otp_code: otpCode }),
  });
}

export async function overrideTransfer(transactionId: string, reason: string): Promise<{ accepted: boolean; message: string }> {
  return request("/transactions/override", {
    method: "POST",
    body: JSON.stringify({ transaction_id: transactionId, reason }),
  });
}
