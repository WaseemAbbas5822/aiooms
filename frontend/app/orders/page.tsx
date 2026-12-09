"use client";
import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Shell from "@/components/Shell";
import { Order, listOrders, setOrderStatus, setTracking } from "@/lib/api";
import { printSlip } from "@/lib/slip";
import { money, statusBg } from "@/lib/ui";

const STATUSES = ["Pending", "Confirmed", "Dispatched", "Delivered", "Returned", "Cancelled"];
const OPEN = ["Pending", "Confirmed", "Dispatched"];
const channelName: Record<string, string> = { instagram: "Instagram", facebook: "Facebook", shop: "Shop page" };

export default function OrdersPage() {
  const router = useRouter();
  const [orders, setOrders] = useState<Order[] | null>(null);
  const [filter, setFilter] = useState("All");
  const [error, setError] = useState("");

  const fail = useCallback((err: unknown) => {
    const m = (err as Error).message;
    if (m === "UNAUTHORIZED") router.replace("/login");
    else setError(m);
  }, [router]);

  const load = useCallback(() => listOrders().then(setOrders).catch(fail), [fail]);

  useEffect(() => {
    if (!localStorage.getItem("token")) {
      router.replace("/login");
      return;
    }
    load();
  }, [router, load]);

  const act = (fn: () => Promise<unknown>) => { setError(""); fn().then(load).catch(fail); };
  const all = orders ?? [];
  const shown = all.filter((o) => filter === "All" || o.status === filter);
  const cod = all.filter((o) => OPEN.includes(o.status)).reduce((n, o) => n + o.total, 0);
  const chip = (on: boolean) => ({ height: 36, padding: "0 14px", fontSize: 14, cursor: "pointer", border: on ? 0 : "1px solid #6B7B81", background: on ? "#4D67A5" : "#fff", color: on ? "#fff" : "#021F28" });

  return (
    <Shell>
      <header className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="m-0 text-[28px] font-bold leading-[34px]">Orders</h1>
          <p className="mut mb-0 mt-1 text-[15px]">Pending → Confirmed → Dispatched → Delivered, or Returned or Cancelled</p>
        </div>
        <div className="card !px-5 !py-3" style={{ background: "#DFFCF3" }}>
          <span className="mut text-[13px]">Cash on delivery to collect</span>
          <div className="text-2xl font-bold">{money(cod)}</div>
        </div>
      </header>

      <div className="flex flex-wrap gap-2" role="group" aria-label="Filter by status">
        {["All", ...STATUSES].map((s) => (
          <button key={s} type="button" className="chip" aria-pressed={filter === s} style={chip(filter === s)} onClick={() => setFilter(s)}>
            {s} {s === "All" ? all.length : all.filter((o) => o.status === s).length}
          </button>
        ))}
      </div>

      {error && <p role="alert" className="m-0 rounded-lg bg-[#FFE4EB] p-3 text-sm">{error}</p>}

      <section className="card !p-2 pb-1">
        {orders && shown.length === 0 ? (
          <p className="mut p-6 text-center">{all.length === 0 ? "No orders yet. Open a chat in the Inbox and tap Add to order." : "No orders with this status."}</p>
        ) : (
          <div className="overflow-x-auto">
            <table>
              <thead>
                <tr><th>ORDER</th><th>CUSTOMER</th><th>ITEMS</th><th>TOTAL</th><th>CHANNEL</th><th>STATUS</th><th>CHANGE STATUS</th><th /></tr>
              </thead>
              <tbody>
                {shown.map((o) => {
                  const tracked = ["Dispatched", "Delivered"].includes(o.status);
                  return (
                    <tr key={o.id}>
                      <td className="whitespace-nowrap">#{o.id}</td>
                      <td style={{ minWidth: 130 }}>
                        <div className="font-semibold">{o.customer_name}</div>
                        {o.customer_contact && <div className="mut whitespace-nowrap text-[13px]">{o.customer_contact}</div>}
                      </td>
                      <td style={{ minWidth: 170 }}>
                        {o.product_title}{o.variant_label === "- / -" ? "" : `, ${o.variant_label}`} × {o.quantity}
                        {o.address && <div className="mut text-[13px]">{o.address}</div>}
                      </td>
                      <td className="whitespace-nowrap">{money(o.total)}</td>
                      <td className="whitespace-nowrap">{channelName[o.channel] ?? "-"}</td>
                      <td><span className="chip" style={{ background: statusBg[o.status] ?? "#E3EAEC", border: o.status === "Delivered" ? "1px solid #6B7B81" : undefined }}>{o.status}</span></td>
                      <td style={{ minWidth: 170 }}>
                        {o.next_statuses.length === 0 ? (
                          <span className="mut">{o.status === "Delivered" ? "Complete" : o.status === "Cancelled" || o.status === "Returned" ? "Stock restored" : ""}</span>
                        ) : (
                          <>
                            <label className="sr" htmlFor={`s${o.id}`}>Status of order {o.id}</label>
                            <select className="inp" id={`s${o.id}`} style={{ height: 36, width: 150 }} value={o.status}
                              onChange={(e) => act(() => setOrderStatus(o.id, e.target.value))}>
                              {[o.status, ...o.next_statuses].map((s) => <option key={s}>{s}</option>)}
                            </select>
                          </>
                        )}
                        {tracked && (
                          <div className="mt-2 flex gap-2">
                            <label className="sr" htmlFor={`c${o.id}`}>Courier for order {o.id}</label>
                            <input className="inp" id={`c${o.id}`} placeholder="Courier" defaultValue={o.courier} style={{ height: 36, width: 72 }}
                              onBlur={(e) => e.target.value !== o.courier && act(() => setTracking(o.id, e.target.value, o.tracking_number))} />
                            <label className="sr" htmlFor={`t${o.id}`}>Tracking number for order {o.id}</label>
                            <input className="inp" id={`t${o.id}`} placeholder="Tracking no." defaultValue={o.tracking_number} style={{ height: 36, width: 100 }}
                              onBlur={(e) => e.target.value !== o.tracking_number && act(() => setTracking(o.id, o.courier, e.target.value))} />
                          </div>
                        )}
                      </td>
                      <td><button type="button" className="btn s whitespace-nowrap" style={{ height: 36 }} onClick={() => printSlip(o)}>Print slip</button></td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>
      <p className="mut m-0 text-[13px]">Stock drops when an order is created and comes back if it is cancelled or returned.</p>
    </Shell>
  );
}
