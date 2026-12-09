"use client";
import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import Icon from "@/components/Icon";
import { AdminOverview, AdminVendor, Product, getAdminOverview, getMe, listAdminVendors, listVendorProducts, logout, setVendorActive, setVendorApproved, setVendorPlan } from "@/lib/api";
import { money, statusBg } from "@/lib/ui";

const channelBg: Record<string, string> = { instagram: "#0181B3", facebook: "#4D67A5", shop: "#00B5B5" };
const channelName: Record<string, string> = { instagram: "Instagram", facebook: "Facebook", shop: "Shop page" };

function Stat({ label, value, note }: { label: string; value: React.ReactNode; note?: string }) {
  return (
    <div className="card">
      <div className="mut text-[13px]">{label}</div>
      <div className="text-[30px] font-bold leading-10 tracking-tight">{value}</div>
      {note && <div className="mut text-[13px]">{note}</div>}
    </div>
  );
}

export default function AdminPage() {
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [vendors, setVendors] = useState<AdminVendor[]>([]);
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const [open, setOpen] = useState<AdminVendor | null>(null);
  const [items, setItems] = useState<Product[]>([]);

  const handleError = useCallback((err: unknown) => {
    const msg = (err as Error).message;
    if (msg === "UNAUTHORIZED") router.replace("/login");
    else setError(msg);
  }, [router]);

  const load = useCallback(async (q: string) => {
    try {
      const [o, v] = await Promise.all([getAdminOverview(), listAdminVendors(q)]);
      setOverview(o);
      setVendors(v);
      setError("");
    } catch (err) {
      handleError(err);
    }
  }, [handleError]);

  useEffect(() => {
    if (!localStorage.getItem("token")) {
      router.replace("/login");
      return;
    }
    getMe()
      .then((me) => {
        if (me.role !== "admin") return router.replace("/dashboard");
        setReady(true);
        load("");
      })
      .catch(handleError);
  }, [router, load, handleError]);

  async function toggle(v: AdminVendor) {
    if (!confirm(`${v.is_active ? "Suspend" : "Reactivate"} ${v.shop_name}?`)) return;
    try {
      await setVendorActive(v.id, !v.is_active);
      await load(search);
    } catch (err) {
      handleError(err);
    }
  }

  async function approve(v: AdminVendor) {
    if (!confirm(`${v.is_approved ? "Hide" : "Approve"} ${v.shop_name}?`)) return;
    try {
      await setVendorApproved(v.id, !v.is_approved);
      await load(search);
    } catch (err) {
      handleError(err);
    }
  }

  async function setPlan(v: AdminVendor) {
    const next = v.plan === "standard" ? "free" : "standard";
    if (!confirm(`Switch ${v.shop_name} to the ${next} plan?`)) return;
    try {
      await setVendorPlan(v.id, next);
      await load(search);
    } catch (err) {
      handleError(err);
    }
  }

  async function viewProducts(v: AdminVendor) {
    if (open?.id === v.id) { setOpen(null); return; }
    try {
      setItems(await listVendorProducts(v.id));
      setOpen(v);
    } catch (err) {
      handleError(err);
    }
  }

  const pending = vendors.filter((v) => !v.is_approved).length;

  if (!ready) return <div className="app min-h-screen p-8"><p className="mut">Loading...</p></div>;
  const o = overview;
  const maxMsg = Math.max(1, ...Object.values(o?.messages_by_channel ?? {}));

  return (
    <div className="app min-h-screen">
      <main className="mx-auto flex max-w-[1200px] flex-col gap-6 px-5 py-8 md:px-10">
        <header className="hero flex flex-wrap items-center justify-between gap-4 p-6 md:p-9">
          <div className="relative">
            <span className="chip glass" style={{ height: 28, padding: "0 14px", color: "#DFFCF3" }}>Platform admin</span>
            <h1 className="mb-1 mt-3.5 text-[34px] font-bold leading-[38px] tracking-tight md:text-[44px] md:leading-[48px]">Platform overview</h1>
            <p className="m-0 text-base opacity-90">All shops and sellers on AIOOMS. Counts only, never message text.</p>
          </div>
          <button type="button" className="btn" style={{ color: "#DFFCF3", boxShadow: "inset 0 0 0 1px rgba(255,255,255,.4)" }}
            onClick={() => { logout(); router.replace("/login"); }}>
            <Icon name="logout" /> Log out
          </button>
        </header>

        {error && <p role="alert" className="m-0 rounded-lg bg-[#FFE4EB] p-3 text-sm">{error}</p>}

        {o && (
          <>
            <section aria-label="Vendors" className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(min(180px,100%),1fr))" }}>
              <Stat label="Total vendors" value={o.vendors.total} />
              <Stat label="Active" value={o.vendors.active} />
              <Stat label="Suspended" value={<span className="flex items-center gap-2">{o.vendors.suspended}{o.vendors.suspended > 0 && <span className="chip" style={{ background: "#F44D78" }}>Review</span>}</span>} />
              <Stat label="New today" value={o.vendors.new_today} />
              <Stat label="New, 7 days" value={o.vendors.new_7_days} />
              <Stat label="New, 30 days" value={o.vendors.new_30_days} />
            </section>
            <section aria-label="Platform totals" className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(min(200px,100%),1fr))" }}>
              <Stat label="Products" value={o.totals.products} />
              <Stat label="Orders" value={o.totals.orders} />
              <Stat label="Incoming messages" value={o.totals.messages} />
              <Stat label="Sales" value={<span className="whitespace-nowrap">{money(o.totals.sales)}</span>} note="Excludes cancelled and returned" />
              <Stat label="Low-stock items" value={o.low_stock_items} />
            </section>
            <section className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(min(420px,100%),1fr))" }}>
              <div className="card">
                <h2 className="h2">Orders by status</h2>
                <div className="mt-4 flex flex-wrap gap-2">
                  {Object.entries(o.orders_by_status).map(([s, n]) => (
                    <span key={s} className="chip" style={{ height: 32, padding: "0 14px", background: statusBg[s] ?? "#E3EAEC", border: s === "Delivered" ? "1px solid #6B7B81" : undefined }}>{s} <b className="ml-1.5">{n}</b></span>
                  ))}
                </div>
              </div>
              <div className="card">
                <h2 className="h2">Messages by channel</h2>
                <div className="mt-4 flex flex-col gap-4">
                  {Object.entries(o.messages_by_channel).map(([c, n]) => (
                    <div key={c}>
                      <div className="mb-1.5 flex justify-between text-sm"><span className="font-semibold">{channelName[c] ?? c}</span><span>{n}</span></div>
                      <div className="h-3 rounded-md bg-[rgba(2,31,40,.1)]"><div className="bar h-3 rounded-md" style={{ width: `${(n / maxMsg) * 100}%`, background: channelBg[c] ?? "#4D67A5" }} /></div>
                    </div>
                  ))}
                </div>
              </div>
            </section>
          </>
        )}

        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3"><h2 className="m-0 text-2xl font-semibold leading-[30px]">Shops and sellers ({vendors.length})</h2>{pending > 0 && <span className="chip" style={{ background: "#FFE9A8", border: "1px solid #6B7B81" }}>{pending} waiting for approval</span>}</div>
          <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); load(search); }}>
            <label className="sr" htmlFor="vs">Search shops</label>
            <input className="inp" id="vs" type="search" style={{ width: 260 }} placeholder="Search by name, email or shop" value={search} onChange={(e) => setSearch(e.target.value)} />
            <button className="btn p">Search</button>
          </form>
        </div>

        <section className="card !p-2 pb-1">
          <div className="overflow-x-auto">
            <table>
              <thead><tr><th>SHOP</th><th>OWNER EMAIL</th><th>JOINED</th><th>PRODUCTS</th><th>ORDERS</th><th>MESSAGES</th><th>SALES</th><th>FACEBOOK</th><th>STATUS</th><th /></tr></thead>
              <tbody>
                {vendors.map((v) => (
                  <tr key={v.id}>
                    <td><div className="font-semibold">{v.shop_name}</div><Link href={`/business/${v.shop_slug}`} className="text-[13px] !text-[#4D67A5]">/business/{v.shop_slug}</Link></td>
                    <td>{v.email}</td>
                    <td className="whitespace-nowrap">{v.joined ? new Date(v.joined).toLocaleDateString("en-GB") : "-"}</td>
                    <td>{v.products}</td><td>{v.orders}</td><td>{v.messages}</td>
                    <td className="whitespace-nowrap">{money(v.sales)}</td>
                    <td><span className="chip" style={{ background: v.facebook_connected ? "#00B5B5" : "#fff", border: v.facebook_connected ? undefined : "1px solid #6B7B81" }}>{v.facebook_connected ? "Connected" : "No"}</span></td>
                    <td><div className="flex flex-wrap gap-1.5"><span className="chip" style={{ background: v.is_active ? "#DFFCF3" : "#F44D78", border: v.is_active ? "1px solid #6B7B81" : undefined }}>{v.is_active ? "Active" : "Suspended"}</span>{!v.is_approved && <span className="chip" style={{ background: "#FFE9A8", border: "1px solid #6B7B81" }}>Pending</span>}<span className="chip" style={{ background: v.plan === "standard" ? "#DFFCF3" : "#fff", border: "1px solid #6B7B81" }}>{v.plan === "standard" ? "Standard" : "Free"}</span>{v.plan_request && v.plan !== "standard" && <span className="chip" style={{ background: "#FFE9A8", border: "1px solid #6B7B81" }}>Upgrade requested</span>}</div></td>
                    <td><div className="flex gap-1.5"><button type="button" className="btn s" style={{ height: 36 }} onClick={() => viewProducts(v)}>Products</button><button type="button" className={v.is_approved ? "btn s" : "btn p"} style={{ height: 36 }} onClick={() => approve(v)}>{v.is_approved ? "Hide" : "Approve"}</button><button type="button" className="btn s" style={{ height: 36 }} onClick={() => toggle(v)}>{v.is_active ? "Suspend" : "Reactivate"}</button><button type="button" className={v.plan_request && v.plan !== "standard" ? "btn p" : "btn s"} style={{ height: 36 }} onClick={() => setPlan(v)}>{v.plan === "standard" ? "Set Free" : "Activate Standard"}</button></div></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {vendors.length === 0 && <p className="mut p-6 text-center text-sm">No shops found.</p>}
        </section>
        {open && (
          <section className="card">
            <h2 className="h2">Products of {open.shop_name} ({items.length})</h2>
            {items.length === 0 ? <p className="mut mt-3 text-sm">No products yet.</p> : (
              <div className="mt-3 flex flex-col gap-2">
                {items.map((p) => (
                  <div key={p.id} className="flex flex-wrap items-center justify-between gap-2 border-b pb-2 text-sm" style={{ borderColor: "rgba(2,31,40,.1)" }}>
                    <span className="font-semibold">{p.title}</span>
                    <span>{money(p.price)} · stock {p.variants.reduce((s, x) => s + x.stock, 0)}</span>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}
      </main>
    </div>
  );
}
