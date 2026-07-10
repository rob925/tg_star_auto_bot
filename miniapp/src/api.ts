// Backend API client. Protected requests include Telegram initData.
import { getInitData } from "./telegram";

const BASE = "";

export type ProductType = "stars" | "premium";

export interface CatalogItem {
  product_type: ProductType;
  quantity: number;
  label: string;
  badge: string | null;
  price_display: number;
  price_ton: number;
  display_currency: string;
}

export interface Catalog {
  stars: CatalogItem[];
  premium: CatalogItem[];
  display_currency: string;
}

export interface Order {
  id: number;
  product_type: ProductType;
  quantity: number;
  recipient_username: string;
  price_ton: number;
  price_display: number;
  display_currency: string;
  status: string;
}

export interface Invoice {
  method: string;
  order_id: number;
  status: string;
  pay_to: string | null;
  amount_ton: number | null;
  comment: string | null;
  ton_deeplink: string | null;
  payment_url: string | null;
  expires_in_minutes: number;
}

export interface PaymentStatus {
  order_id: number;
  payment_status: string;
  order_status: string;
}

async function req<T>(path: string, options: RequestInit = {}): Promise<T> {
  const { headers, ...rest } = options;
  const resp = await fetch(`${BASE}${path}`, {
    cache: "no-store",
    ...rest,
    headers: {
      ...(rest.body ? { "Content-Type": "application/json" } : {}),
      ...(headers || {}),
    },
  });
  if (!resp.ok) {
    let detail = `HTTP ${resp.status}`;
    try {
      const data = await resp.json();
      detail = data.detail || detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  try {
    return (await resp.json()) as T;
  } catch {
    throw new Error("Backend returned a non-JSON response");
  }
}

export function getCatalog(): Promise<Catalog> {
  return req<Catalog>("/api/catalog");
}

export function createOrder(
  product_type: ProductType,
  quantity: number,
  recipient_username: string
): Promise<Order> {
  return req<Order>("/api/orders", {
    method: "POST",
    body: JSON.stringify({
      init_data: getInitData(),
      product_type,
      quantity,
      recipient_username,
    }),
  });
}

export function getMyOrders(): Promise<Order[]> {
  return req<Order[]>("/api/orders/my", {
    method: "POST",
    body: JSON.stringify({ init_data: getInitData() }),
  });
}

export function createPayment(order_id: number, method: string): Promise<Invoice> {
  return req<Invoice>("/api/payments", {
    method: "POST",
    body: JSON.stringify({ init_data: getInitData(), order_id, method }),
  });
}

export function checkPayment(order_id: number): Promise<PaymentStatus> {
  return req<PaymentStatus>("/api/payments/check", {
    method: "POST",
    body: JSON.stringify({ init_data: getInitData(), order_id }),
  });
}
