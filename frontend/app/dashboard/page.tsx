"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import Shell from "@/components/Shell";
import Icon from "@/components/Icon";
import { DashboardSummary, Order, getDashboardSummary, getMe, listOrders } from "@/lib/api";
import { money, statusBg } from "@/lib/ui";

const channels = [
  { key: "instagram", label: "Instagram", color: "#0181B3" },
  { key: "facebook", label: "Facebook", color: "#4D67A5" },
  { key: "shop", label: "Shop page", color: "#00B5B5" },
];

function greeting() {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening";
}

export default function DashboardPage() {
  const router = useRouter();
  const [me, setMe] = useState<{ name: string; shop_slug: string; is_approved: boolean } | null>(null);
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [orders, setOrders] = useState<Order[]>([]);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!localStorage.getItem("token")) {
      router.replace("/login");
      return;
    }
    Promise.all([getMe(), getDashboardSummary(), listOrders()])
      .then(([m, d, o]) => {
        if (m.role === "admin") router.replace("/admin");
        setMe(m);
        setData(d);
        setOrders(o.slice(0, 4));
      })
      .catch((err: Error) => (err.message === "UNAUTHORIZED" ? router.replace("/login") : setError(err.message)));
  }, [router]);

  if (!data || !me)
    return (
      <Shell>
        <p className={error ? "rounded-lg bg-[#FFE4EB] p-3 text-sm" : "mut"}>{error || "Loading your shop..."}</p>
      </Shell>
    );

  const { daily, totals } = data;
  const shopUrl = `${window.location.origin}/business/${me.shop_slug}`;
  const maxEnq = Math.max(1, ...data.products_performance.map((p) => p.enquiries));
  const maxMsg = Math.max(1, ...channels.map((c) => data.messages_by_channel[c.key] ?? 0));
  const stat = (icon: "orders" | "cart" | "chat" | "box", label: string, value: React.ReactNode, note: string) => (
    <div className="card flex items-start gap-4">
      <span className="ico"><Icon name={icon} size={22} /></span>
      <div>
        <div className="mut text-[13px]">{label}</div>
        <div className="text-[30px] font-bold leading-10 tracking-tight">{value}</div>
        <div className="mut text-[13px]">{note}</div>
      </div>
    </div>
  );

  return (
    <Shell>
      <section aria-label="Today at a glance" className="hero flex flex-wrap items-end justify-between gap-8 p-6 md:p-10">
        <div className="relative max-w-[560px]">
          <span className="chip glass" style={{ height: 28, padding: "0 14px", color: "#DFFCF3" }}>
            {new Date().toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" })}
          </span>
          <h1 className="mb-2.5 mt-[18px] text-[34px] font-bold leading-[38px] tracking-tight md:text-[52px] md:leading-[56px]">
            {greeting()}, {me.name.split(" ")[0]}
          </h1>
          <p className="m-0 text-lg leading-7 opacity-90">
            {daily.orders_today} {daily.orders_today === 1 ? "order" : "orders"} today and {money(daily.cod_to_collect)} to collect on delivery.{" "}
            {totals.waiting_chats} {totals.waiting_chats === 1 ? "chat is" : "chats are"} waiting for your reply.
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link className="btn cta" href="/inbox"><Icon name="chat" /> Reply to messages</Link>
            <Link className="btn" href="/products/edit" style={{ color: "#DFFCF3", boxShadow: "inset 0 0 0 1px rgba(255,255,255,.4)" }}>
              <Icon name="plus" /> Add product
            </Link>
          </div>
        </div>
        <div className="glass relative min-w-[290px] px-[22px] py-5">{/* no float: it holds buttons, which must not move */}
          <div className="text-[13px] opacity-80">Your shop link</div>
          <div className="mb-3.5 mt-1 break-all text-[21px] font-semibold">aiooms/business/{me.shop_slug}</div>
          {!me.is_approved && <p className="m-0 max-w-[300px] text-sm opacity-90">Your shop is waiting for approval. The link will start working once the admin approves it. You can add products meanwhile.</p>}
          {me.is_approved && <div className="flex flex-wrap gap-2">
            <button type="button" className="btn" style={{ height: 40, background: "#DFFCF3", color: "#021F28" }}
              onClick={() => { navigator.clipboard.writeText(shopUrl); setCopied(true); setTimeout(() => setCopied(false), 1800); }}>
              {copied ? "Copied" : "Copy link"}
            </button>
            <a className="btn" href={`/business/${me.shop_slug}`}
              style={{ height: 40, color: "#DFFCF3", boxShadow: "inset 0 0 0 1px rgba(255,255,255,.4)" }}>
              <Icon name="external" /> View shop
            </a>
          </div>}
        </div>
      </section>

      <section aria-label="Today" className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(min(230px,100%),1fr))" }}>
        {stat("orders", "Orders today", daily.orders_today, `${data.orders_by_status.Pending ?? 0} waiting for confirmation`)}
        {stat("cart", "Cash on delivery to collect", <span className="whitespace-nowrap">{money(daily.cod_to_collect)}</span>, `${data.orders_by_status.Dispatched ?? 0} orders out for delivery`)}
        {stat("chat", "Chats waiting for reply", totals.waiting_chats, `${totals.messages} customer messages in total`)}
        {stat("box", "Running low", (
          <span className="flex flex-wrap items-center gap-2.5">
            {daily.low_stock_count} {daily.low_stock_count === 1 ? "item" : "items"}
            {daily.low_stock_count > 0 && <span className="chip" style={{ background: "#F44D78" }}>Restock soon</span>}
          </span>
        ), "At or below each product's alert level")}
      </section>

      <section className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(min(420px,100%),1fr))" }}>
        <div className="card">
          <h2 className="h2">Top products</h2>
          <p className="mut mb-3 mt-0.5 text-[13px]">Enquiries from chats, and how many became orders</p>
          {data.products_performance.length === 0 && <p className="mut text-sm">No enquiries or orders yet.</p>}
          {data.products_performance.slice(0, 5).map((p) => (
            <div key={p.title} className="grid items-center gap-3 border-t border-[rgba(2,31,40,.08)] py-3 text-sm"
              style={{ gridTemplateColumns: "minmax(0,1.3fr) minmax(0,1fr) 56px" }}>
              <span className="truncate font-semibold">{p.title}</span>
              <div className="flex items-center gap-2">
                <div className="h-2 flex-1 rounded bg-[rgba(2,31,40,.1)]">
                  <div className="bar h-2 rounded bg-[#0181B3]" style={{ width: `${(p.enquiries / maxEnq) * 100}%` }} />
                </div>
                <span className="w-6 text-right">{p.enquiries}</span>
              </div>
              <span className="text-right">{p.orders} {p.orders === 1 ? "order" : "orders"}</span>
            </div>
          ))}
        </div>
        <div className="card">
          <h2 className="h2">Messages by channel</h2>
          <p className="mut mb-4 mt-0.5 text-[13px]">{totals.messages} customer messages</p>
          <div className="flex flex-col gap-5">
            {channels.map((c) => {
              const n = data.messages_by_channel[c.key] ?? 0;
              return (
                <div key={c.key}>
                  <div className="mb-1.5 flex justify-between text-sm"><span className="font-semibold">{c.label}</span><span>{n}</span></div>
                  <div className="h-3 rounded-md bg-[rgba(2,31,40,.1)]">
                    <div className="bar h-3 rounded-md" style={{ width: `${(n / maxMsg) * 100}%`, background: c.color }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      <section className="grid gap-4" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(min(420px,100%),1fr))" }}>
        <div className="card">
          <div className="flex items-center justify-between gap-3">
            <h2 className="h2">Running low</h2>
            <Link href="/products" className="text-sm font-semibold !text-[#4D67A5]">Manage stock</Link>
          </div>
          {data.low_stock_items.length === 0 && <p className="mut mt-3 text-sm">Nothing is running low.</p>}
          {data.low_stock_items.slice(0, 5).map((i, n) => (
            <div key={`${i.product_id}-${n}`} className="mt-3 flex items-center justify-between gap-3 border-t border-[rgba(2,31,40,.08)] pt-3">
              <div>
                <div className="text-sm font-semibold">{i.title}</div>
                <div className="mut text-[13px]">{[i.size, i.colour].filter(Boolean).join(" / ") || "Single option"}</div>
              </div>
              <span className="chip" style={{ background: i.stock === 0 ? "#E3EAEC" : "#F44D78" }}>{i.stock === 0 ? "Sold out" : `${i.stock} left`}</span>
            </div>
          ))}
        </div>
        <div className="card">
          <div className="flex items-center justify-between gap-3">
            <h2 className="h2">Recent orders</h2>
            <Link href="/inbox" className="text-sm font-semibold !text-[#4D67A5]">All orders</Link>
          </div>
          {orders.length === 0 ? (
            <p className="mut mt-3 text-sm">No orders yet. Open a chat and tap Make order.</p>
          ) : (
            <div className="mt-2 overflow-x-auto">
              <table>
                <thead><tr><th>ORDER</th><th>CUSTOMER</th><th>TOTAL</th><th>STATUS</th></tr></thead>
                <tbody>
                  {orders.map((o) => (
                    <tr key={o.id}>
                      <td>#{o.id}</td><td>{o.customer_name}</td><td>{money(o.total)}</td>
                      <td><span className="chip" style={{ background: statusBg[o.status] ?? "#E3EAEC" }}>{o.status}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </section>
    </Shell>
  );
}
