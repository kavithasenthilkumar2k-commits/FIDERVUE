export type RiskLevel = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
export type Decision = "PROCEED" | "VERIFY_OTP" | "HOLD_FOR_REVIEW" | "BLOCK";

export interface User {
  id: string;
  name: string;
  email: string;
  usual_city: string;
  trusted_device_id: string;
  daily_transfer_limit: number;
  average_transfer_amount: number;
}

export interface Beneficiary {
  id: string;
  name: string;
  bank: string;
  account_hint: string;
  risk_tag: "trusted" | "new" | "mule_suspected";
}

export interface TransactionRequest {
  user_id: string;
  beneficiary_id: string;
  amount: number;
  channel: "upi" | "imps" | "neft" | "card";
  device_id: string;
  ip_city: string;
  hour_of_day: number;
  note: string;
}

export interface EngineSignal {
  name: string;
  score: number;
  reasons: string[];
  features: Record<string, unknown>;
}

export interface RiskResult {
  transaction_id: string;
  score: number;
  level: RiskLevel;
  decision: Decision;
  reasons: string[];
  engine_signals: EngineSignal[];
  explanation: string;
  otp_required: boolean;
  simulated: boolean;
}

export interface DashboardResponse {
  user: User;
  beneficiaries: Beneficiary[];
  recent_results: RiskResult[];
}

export interface SecurityHoldResponse {
  transaction_id: string;
  held: boolean;
  message: string;
}

export interface Scenario {
  id: string;
  name: string;
  description: string;
  request: TransactionRequest;
}
