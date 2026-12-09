export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "https://aiooms-api.onrender.com";

// Adds a header so ngrok (free plan) does not show its browser warning page.
export function apiFetch(url: string, init: RequestInit = {}) {
  const headers = new Headers(init.headers);
  headers.set("ngrok-skip-browser-warning", "true");
  return fetch(url, { ...init, headers });
}

export type Variant = { id?: number; size: string; colour: string; stock: number };
export type Product = {
  id: number;
  title: string;
  description: string;
  price: number;
  image_url: string;
  low_stock_level: number;
  variants: Variant[];
  low_stock: boolean;
};
export type ProductInput = Omit<Product, "id" | "low_stock">;

export async function registerVendor(data: {
  name: string;
  email: string;
  password: string;
  shop_name: string;
}) {
  const res = await apiFetch(`${API_URL}/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  const body = await res.json();
  if (!res.ok) throw new Error(detailText(body.detail, "Registration failed"));
  localStorage.setItem("token", body.access_token); // signed in straight away, no second log-in
  return body;
}

// FastAPI sends a string for our own errors but a list of {msg} objects for validation errors.
function detailText(detail: unknown, fallback: string): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail[0]?.msg) return detail.map((d) => d.msg).join(". ");
  return fallback;
}

export async function loginVendor(email: string, password: string) {
  const form = new URLSearchParams();
  form.set("username", email);
  form.set("password", password);
  const res = await apiFetch(`${API_URL}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: form,
  });
  const body = await res.json();
  if (!res.ok) throw new Error(detailText(body.detail, "Login failed"));
  localStorage.setItem("token", body.access_token);
  return body;
}

export function logout() {
  localStorage.removeItem("token");
}

async function authFetch(path: string, options: RequestInit = {}) {
  const token = localStorage.getItem("token") || "";
  const res = await apiFetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
  });
  if (res.status === 401) {
    localStorage.removeItem("token");
    throw new Error("UNAUTHORIZED");
  }
  if (!res.ok) {
    const b = await res.json().catch(() => ({}));
    throw new Error(typeof b.detail === "string" ? b.detail : "Request failed");
  }
  if (res.status === 204) return null;
  return res.json();
}

export const getMe = () => authFetch("/auth/me");
export const requestUpgrade = () => authFetch("/plan/request", { method: "POST" });
export const setVendorPlan = (id: number, plan: string) =>
  authFetch(`/admin/vendors/${id}/plan`, { method: "PATCH", body: JSON.stringify({ plan }) });
export const listProducts = (): Promise<Product[]> => authFetch("/products");
export const createProduct = (d: ProductInput) =>
  authFetch("/products", { method: "POST", body: JSON.stringify(d) });
export const updateProduct = (id: number, d: ProductInput) =>
  authFetch(`/products/${id}`, { method: "PUT", body: JSON.stringify(d) });
export const deleteProduct = (id: number) =>
  authFetch(`/products/${id}`, { method: "DELETE" });


export type InboxMessage = {
  id: number;
  customer_name: string;
  customer_contact: string;
  channel: string;
  direction: string;
  thread: string;
  text: string;
  created_at: string | null;
  product: {
    id: number;
    title: string;
    variants: { id: number; size: string; colour: string; stock: number }[];
  } | null;
};
export type Order = {
  id: number;
  customer_name: string;
  customer_contact: string;
  address: string;
  channel: string;
  courier: string;
  tracking_number: string;
  next_statuses: string[];
  product_title: string;
  variant_label: string;
  quantity: number;
  unit_price: number;
  total: number;
  status: string;
};

export const listMessages = (): Promise<InboxMessage[]> => authFetch("/messages");
export const replyMessage = (id: number, text: string) =>
  authFetch(`/messages/${id}/reply`, { method: "POST", body: JSON.stringify({ text }) });
export const simulateMessage = (d: {
  customer_name: string;
  channel: string;
  text: string;
  product_id: number | null;
}) => authFetch("/messages/simulate", { method: "POST", body: JSON.stringify(d) });
export const listOrders = (): Promise<Order[]> => authFetch("/orders");
export const createOrder = (d: {
  message_id: number;
  variant_id: number;
  quantity: number;
  phone: string;
  address: string;
}) =>
  authFetch("/orders", { method: "POST", body: JSON.stringify(d) });
export const setOrderStatus = (id: number, status: string) =>
  authFetch(`/orders/${id}/status`, { method: "PATCH", body: JSON.stringify({ status }) });

export const setTracking = (id: number, courier: string, tracking_number: string) =>
  authFetch(`/orders/${id}/tracking`, { method: "PATCH", body: JSON.stringify({ courier, tracking_number }) });
export const updateProfile = (name: string, shop_name: string, shop_slug?: string) =>
  authFetch("/auth/me", { method: "PATCH", body: JSON.stringify({ name, shop_name, shop_slug }) });
export const deleteThread = (channel: string, thread: string) =>
  authFetch("/messages/delete-thread", { method: "POST", body: JSON.stringify({ channel, thread }) });
export const changePassword = (current: string, newPassword: string) =>
  authFetch("/auth/password", { method: "POST", body: JSON.stringify({ current, new: newPassword }) })
    // the old token stops working after a password change, so keep the new one
    .then((b) => { localStorage.setItem("token", b.access_token); return b; });

export async function importProducts(file: File): Promise<{ imported: number; warnings: string[] }> {
  const form = new FormData();
  form.set("file", file);
  const res = await apiFetch(`${API_URL}/products/import`, {
    method: "POST",
    headers: { Authorization: `Bearer ${localStorage.getItem("token") || ""}` },
    body: form,
  });
  const b = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof b.detail === "string" ? b.detail : "Import failed");
  return b;
}

export const connectFacebook = (page_id: string, access_token: string) =>
  authFetch("/channels/facebook", { method: "POST", body: JSON.stringify({ page_id, access_token }) });

export async function uploadImage(file: File): Promise<string> {
  const form = new FormData();
  form.set("file", file);
  const res = await apiFetch(`${API_URL}/uploads`, {
    method: "POST",
    headers: { Authorization: `Bearer ${localStorage.getItem("token") || ""}` },
    body: form,
  });
  const b = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof b.detail === "string" ? b.detail : "Upload failed");
  return `${API_URL}${b.url}`;
}

export type DashboardSummary = {
  shop_name: string;
  shop_link: string;
  totals: { products: number; orders: number; messages: number; waiting_chats: number };
  products: { id: number; title: string; total_stock: number; variant_count: number }[];
  low_stock_items: {
    product_id: number;
    title: string;
    size: string;
    colour: string;
    stock: number;
    low_stock_level: number;
  }[];
  orders_by_status: Record<string, number>;
  messages_by_channel: Record<string, number>;
  products_performance: { title: string; enquiries: number; orders: number }[];
  daily: {
    date: string;
    orders_today: number;
    sales_today: number;
    cod_to_collect: number;
    low_stock_count: number;
  };
};

export const getDashboardSummary = (): Promise<DashboardSummary> =>
  authFetch("/dashboard/summary");


export type AdminOverview = {
  vendors: {
    total: number;
    active: number;
    suspended: number;
    new_today: number;
    new_7_days: number;
    new_30_days: number;
  };
  totals: { products: number; orders: number; messages: number; sales: number };
  orders_by_status: Record<string, number>;
  messages_by_channel: Record<string, number>;
  low_stock_items: number;
};

export type AdminVendor = {
  id: number;
  name: string;
  email: string;
  shop_name: string;
  shop_slug: string;
  is_active: boolean;
  is_approved: boolean;
  plan: string;
  plan_request: boolean;
  joined: string | null;
  products: number;
  orders: number;
  messages: number;
  sales: number;
  facebook_connected: boolean;
};

export const getAdminOverview = (): Promise<AdminOverview> => authFetch("/admin/overview");
export const listAdminVendors = (search = ""): Promise<AdminVendor[]> =>
  authFetch(`/admin/vendors?search=${encodeURIComponent(search)}`);
export const setVendorActive = (id: number, is_active: boolean) =>
  authFetch(`/admin/vendors/${id}/active`, { method: "PATCH", body: JSON.stringify({ is_active }) });
export const setVendorApproved = (id: number, is_approved: boolean) =>
  authFetch(`/admin/vendors/${id}/approved`, { method: "PATCH", body: JSON.stringify({ is_approved }) });
export const listVendorProducts = (id: number): Promise<Product[]> =>
  authFetch(`/admin/vendors/${id}/products`);
