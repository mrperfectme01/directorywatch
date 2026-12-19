export const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Listing = {
  listing_id: string;
  plan: string;
  npi: string | null;
  npi_valid: boolean;
  name: string;
  specialty_text: string;
  address: string;
  city: string;
  zip: string;
  match_method: "npi" | "name_address" | null;
  nppes_address: string | null;
  months_since_last_claim: number | null;
  risk: number;
  reasons: string[];
  decision: "accept" | "reject" | null;
};

export type PlanRow = { plan: string; listings: number; flagged: number; flag_rate: number } & Record<string, number | string>;

export type Summary = {
  data_source: string;
  scorer: string;
  listings: number;
  plans: number;
  flagged: number;
  npi_check_digit_fail: number;
  matched_by_name_address: number;
  reviewed: number;
  confirmed_ghost: number;
};

export async function get<T>(path: string): Promise<T> {
  const r = await fetch(`${API}${path}`, { cache: "no-store" });
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r.json();
}

export async function decide(id: string, decision: "accept" | "reject") {
  const r = await fetch(`${API}/api/listings/${encodeURIComponent(id)}/decision`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ decision }),
  });
  if (!r.ok) throw new Error(`decision failed: ${r.status}`);
}
