"use client";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { deleteThread } from "@/lib/api";
import { useRouter } from "next/navigation";
import Shell from "@/components/Shell";
import Icon from "@/components/Icon";
import { InboxMessage, Product, createOrder, listMessages, listProducts, replyMessage, simulateMessage } from "@/lib/api";
import { ago, clock } from "@/lib/time";
import { money } from "@/lib/ui";

const channelName: Record<string, string> = { instagram: "Instagram", facebook: "Facebook", shop: "Shop page" };
const FILTERS = ["all", "instagram", "facebook", "shop"] as const;

const QUICK_REPLIES = [
  "Ji, available hai. COD bhi available hai.",
  "Kitne piece chahiye? Apna address aur phone number bhej dein.",
  "Aapka order confirm kar diya hai. Shukriya!",
  "Aapka order dispatch ho gaya hai, tracking number jald share karta hoon.",
];

type Thread = { key: string; name: string; channel: string; msgs: InboxMessage[]; last: InboxMessage };
type OrderDraft = { forId: number; variantId: number; qty: number; phone: string; address: string };

const label = (v: { size: string; colour: string }) => `${v.size || "-"} / ${v.colour || "-"}`;
const chipStyle = (on: boolean) => ({ height: 32, border: on ? 0 : "1px solid #6B7B81", background: on ? "#4D67A5" : "#fff", color: on ? "#fff" : "#021F28", cursor: "pointer" });

export default function InboxPage() {
  const router = useRouter();
  const [messages, setMessages] = useState<InboxMessage[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [error, setError] = useState("");
  const [selectedKey, setSelectedKey] = useState<string | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [filter, setFilter] = useState<(typeof FILTERS)[number]>("all");
  const [onlyWaiting, setOnlyWaiting] = useState(false);
  const [draft, setDraft] = useState("");
  const [targetId, setTargetId] = useState<number | null>(null);
  const [orderDraft, setOrderDraft] = useState<OrderDraft | null>(null);
  const [showDemo, setShowDemo] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [sim, setSim] = useState({ customer_name: "", channel: "facebook", text: "", product_id: 0 });
  const boxRef = useRef<HTMLDivElement>(null);

  const fail = useCallback((err: unknown) => {
    const m = (err as Error).message;
    if (m === "UNAUTHORIZED") router.replace("/login");
    else setError(m);
  }, [router]);

  const load = useCallback(
    () =>
      Promise.all([listMessages(), listProducts()])
        .then(([m, p]) => {
          setMessages(m);
          setProducts(p);
        })
        .catch(fail),
    [fail]
  );

  useEffect(() => {
    if (!localStorage.getItem("token")) {
      router.replace("/login");
      return;
    }
    load();
    const t = setInterval(load, 5000);
    return () => clearInterval(t);
  }, [router, load]);

  async function act(fn: () => Promise<unknown>) {
    setError("");
    try {
      await fn();
      await load();
    } catch (err) {
      fail(err);
    }
  }

  const threads = useMemo(() => {
    const map = new Map<string, Thread>();
    [...messages].sort((a, b) => a.id - b.id).forEach((m) => {
      const key = `${m.channel}|${m.thread}`;
      const t = map.get(key) ?? { key, name: m.customer_name, channel: m.channel, msgs: [], last: m };
      t.msgs.push(m);
      t.last = m;
      map.set(key, t);
    });
    return Array.from(map.values()).sort((a, b) => b.last.id - a.last.id);
  }, [messages]);

  const waiting = threads.filter((t) => t.last.direction === "in").length;
  const shown = threads.filter((t) => (filter === "all" || t.channel === filter) && (!onlyWaiting || t.last.direction === "in"));
  // selectedKey "" means the vendor closed the chat; null means nothing picked yet, so show the newest
  const current = selectedKey === "" ? null : threads.find((t) => t.key === selectedKey) ?? threads[0] ?? null;
  const incoming = current?.msgs.filter((m) => m.direction === "in") ?? [];
  const lastIncoming = incoming[incoming.length - 1];
  const target = incoming.find((m) => m.id === targetId) ?? lastIncoming;
  const asking = [...(current?.msgs ?? [])].reverse().find((m) => m.product)?.product ?? null;
  const askingProduct = products.find((p) => p.id === asking?.id);

  useEffect(() => {
    if (boxRef.current) boxRef.current.scrollTop = boxRef.current.scrollHeight;
  }, [current?.key, current?.msgs.length]);

  // Every size/colour across the catalogue, so a chat with no product tag can still become an order.
  const variants = products.flatMap((p) => p.variants.map((v) => ({ ...v, id: v.id!, product: p })));
  const firstOk = (pid?: number) => variants.find((v) => v.stock > 0 && (pid === undefined || v.product.id === pid)) ?? variants.find((v) => v.stock > 0);
  const o: OrderDraft | null = !target ? null
    : orderDraft?.forId === target.id ? orderDraft
    : { forId: target.id, variantId: firstOk(target.product?.id)?.id ?? 0, qty: 1, phone: target.customer_contact, address: "" };
  const chosen = variants.find((v) => v.id === o?.variantId);
  const qty = Math.max(1, o?.qty ?? 1);
  const total = (chosen?.product.price ?? 0) * qty;
  const tooMany = !!chosen && qty > chosen.stock;
  const edit = (p: Partial<OrderDraft>) => o && setOrderDraft({ ...o, ...p });

  async function removeChat() {
    setMenuOpen(false);
    if (!current || !confirm(`Delete chat with ${current.name}? This cannot be undone.`)) return;
    const [channel, ...rest] = current.key.split("|");
    await act(() => deleteThread(channel, rest.join("|")));
    setSelectedKey(null);
    setMobileOpen(false);
  }

  function sendReply() {
    const t = draft.trim();
    if (!t || !lastIncoming) return;
    act(async () => {
      await replyMessage(lastIncoming.id, t);
      setDraft("");
    });
  }

  const quick = [
    ...(askingProduct
      ? [`${askingProduct.title}: ${money(askingProduct.price)}. ${askingProduct.variants.filter((v) => v.stock > 0).map(label).join(", ") || "Out of stock"} available. COD available.`]
      : []),
    ...QUICK_REPLIES,
  ];

  return (
    <Shell flush>
      <div className="flex min-h-[calc(100vh-24px)] flex-1 flex-wrap items-stretch overflow-hidden rounded-[28px] bg-white/85"
        style={{ boxShadow: "0 0 0 1px rgba(2,31,40,.06),0 30px 60px -28px rgba(2,31,40,.35),inset 0 1px 0 #fff" }}>
        {/* Conversations */}
        <section aria-label="Conversations" className={`flex min-w-0 flex-[0_0_320px] flex-col border-r border-[rgba(2,31,40,.14)] max-md:flex-[1_1_100%] ${mobileOpen ? "max-md:hidden" : ""}`}>
          <div className="flex items-start justify-between gap-2 px-5 pb-3 pt-6">
            <div>
              <h1 className="m-0 text-2xl font-bold leading-[30px]">Inbox</h1>
              <p className="mut m-0 mt-0.5 text-[13px]">All channels, newest first</p>
            </div>
            <button type="button" className="btn s" style={{ height: 32, padding: "0 12px", fontSize: 13 }} onClick={() => setShowDemo(!showDemo)}>
              {showDemo ? "Close" : "Simulate"}
            </button>
          </div>

          {showDemo && (
            <form className="mx-5 mb-3 flex flex-col gap-2 rounded-2xl bg-[#DFFCF3] p-3"
              onSubmit={(e) => {
                e.preventDefault();
                act(async () => {
                  await simulateMessage({ ...sim, product_id: sim.product_id || null });
                  setSelectedKey(`${sim.channel}|${sim.customer_name}`);
                  setSim({ ...sim, text: "" });
                });
              }}>
              <p className="m-0 text-[13px] font-semibold">Demo: simulate a Facebook or Instagram message</p>
              <label className="sr" htmlFor="sn">Customer name</label>
              <input className="inp" id="sn" style={{ height: 38 }} placeholder="Customer name" value={sim.customer_name} onChange={(e) => setSim({ ...sim, customer_name: e.target.value })} required />
              <div className="flex gap-2">
                <label className="sr" htmlFor="sc">Channel</label>
                <select className="inp" id="sc" style={{ height: 38 }} value={sim.channel} onChange={(e) => setSim({ ...sim, channel: e.target.value })}>
                  <option value="facebook">Facebook</option><option value="instagram">Instagram</option>
                </select>
                <label className="sr" htmlFor="sp">Product</label>
                <select className="inp" id="sp" style={{ height: 38 }} value={sim.product_id} onChange={(e) => setSim({ ...sim, product_id: Number(e.target.value) })}>
                  <option value={0}>No product</option>
                  {products.map((p) => <option key={p.id} value={p.id}>{p.title}</option>)}
                </select>
              </div>
              <label className="sr" htmlFor="sm">Message</label>
              <input className="inp" id="sm" style={{ height: 38 }} placeholder="e.g. medium available hai? kitne ka?" value={sim.text} onChange={(e) => setSim({ ...sim, text: e.target.value })} required />
              <button className="btn p" style={{ height: 38 }}>Add message</button>
            </form>
          )}

          <div className="flex flex-wrap gap-2 px-5 pb-4" role="group" aria-label="Filter chats">
            {FILTERS.map((f) => (
              <button key={f} type="button" className="chip" aria-pressed={filter === f} style={chipStyle(filter === f)} onClick={() => setFilter(f)}>
                {f === "all" ? "All" : channelName[f]}
              </button>
            ))}
            <button type="button" className="chip" aria-pressed={onlyWaiting} style={chipStyle(onlyWaiting)} onClick={() => setOnlyWaiting(!onlyWaiting)}>
              Needs reply {waiting}
            </button>
          </div>

          <div className="flex-1 overflow-y-auto">
            {shown.length === 0 && <p className="mut px-5 py-8 text-center text-sm">{threads.length ? "No chats match this filter." : "No chats yet. Customer messages will appear here."}</p>}
            {shown.map((t, i) => {
              const on = t.key === current?.key;
              const wait = t.last.direction === "in";
              return (
                <button key={t.key} type="button" aria-current={on ? "true" : undefined}
                  className="flex w-full gap-3 px-5 py-3.5 text-left"
                  style={{ background: on ? "#DFFCF3" : "transparent", color: "#021F28", border: 0, borderTop: i ? "1px solid rgba(2,31,40,.08)" : 0, cursor: "pointer" }}
                  onClick={() => { setSelectedKey(t.key); setMobileOpen(true); }}>
                  <span className="flex h-10 w-10 flex-none items-center justify-center rounded-full font-semibold"
                    style={{ background: on ? "#021F28" : "#DFFCF3", color: on ? "#DFFCF3" : "#021F28" }}>{t.name.slice(0, 1).toUpperCase()}</span>
                  <span className="min-w-0 flex-1">
                    <span className="flex justify-between gap-2"><strong className="truncate text-sm">{t.name}</strong><span className="mut text-xs">{ago(t.last.created_at)}</span></span>
                    <span className={`block truncate text-sm ${wait ? "font-semibold" : "mut"}`}>{t.last.direction === "out" ? "You: " : ""}{t.last.text}</span>
                    <span className="mt-1 flex items-center gap-2">
                      <span className="chip" style={{ height: 20, background: "#fff", border: "1px solid #6B7B81" }}>{channelName[t.channel] ?? t.channel}</span>
                      {wait && <><span className="h-2 w-2 rounded-full bg-[#F44D78]" aria-hidden="true" /><span className="sr">Needs reply</span></>}
                    </span>
                  </span>
                </button>
              );
            })}
          </div>
        </section>

        {/* Conversation */}
        <section aria-label={current ? `Conversation with ${current.name}` : "Conversation"} className={`flex min-w-0 flex-[1_1_380px] flex-col ${mobileOpen ? "" : "max-md:hidden"}`}>
          {!current ? (
            <div className="mut flex flex-1 flex-col items-center justify-center gap-2 p-10 text-center">
              <Icon name="chat" size={40} />
              <p className="m-0">Select a chat to start replying</p>
            </div>
          ) : (
            <>
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[rgba(2,31,40,.14)] px-6 py-5">
                <div className="flex flex-1 items-center gap-3">
                  <button type="button" className="btn s md:!hidden" style={{ height: 36, padding: "0 12px" }} onClick={() => setMobileOpen(false)} aria-label="Back to chats">
                    <Icon name="back" size={18} />
                  </button>
                  <span className="flex h-10 w-10 items-center justify-center rounded-full bg-[#021F28] font-semibold text-[#DFFCF3]">{current.name.slice(0, 1).toUpperCase()}</span>
                  <div>
                    <div className="text-base font-semibold">{current.name}</div>
                    <span className="chip" style={{ height: 20, background: "#fff", border: "1px solid #6B7B81" }}>{channelName[current.channel] ?? current.channel}</span>
                  </div>
                  <div className="relative ml-auto">
                    <button type="button" className="btn s" style={{ height: 36, padding: "0 10px" }} aria-label="Chat options" aria-expanded={menuOpen} onClick={() => setMenuOpen(!menuOpen)}>
                      <span aria-hidden="true" className="text-xl leading-none">&#8942;</span>
                    </button>
                    {menuOpen && (
                      <div className="absolute right-0 z-10 mt-1 min-w-[160px] rounded-lg border border-[#6B7B81] bg-white p-1 shadow-lg">
                        <button type="button" className="block w-full rounded px-3 py-2 text-left text-sm !text-[#B3123F] hover:bg-[#FFE4EB]" onClick={removeChat}>Delete chat</button>
                      </div>
                    )}
                  </div>
                </div>
                {asking && (
                  <div className="rounded-lg bg-[#DFFCF3] px-3 py-2 text-[13px]">
                    <span className="mut">Asking about</span>
                    <div className="text-sm font-semibold">{asking.title}{askingProduct ? ` · ${money(askingProduct.price)}` : ""}</div>
                  </div>
                )}
                {/* desktop only: on phones the Back button already returns to the chat list */}
                <button type="button" className="btn s max-md:!hidden" style={{ height: 36 }} onClick={() => setSelectedKey("")}>
                  Close chat
                </button>
              </div>

              {error && <p role="alert" className="m-0 bg-[#FFE4EB] px-6 py-2 text-sm">{error}</p>}

              <div ref={boxRef} className="flex flex-1 flex-col gap-4 overflow-y-auto bg-white p-6" style={{ maxHeight: "calc(100vh - 330px)", minHeight: 240 }}>
                {current.msgs.map((m) => {
                  const out = m.direction === "out";
                  const isTarget = !out && m.id === target?.id;
                  return (
                    <div key={m.id} className="max-w-[78%]" style={{ alignSelf: out ? "flex-end" : "flex-start" }}>
                      <div role={out ? undefined : "button"} tabIndex={out ? undefined : 0} aria-label={out ? undefined : "Use this message for the order"}
                        onClick={out ? undefined : () => setTargetId(m.id)}
                        onKeyDown={out ? undefined : (e) => (e.key === "Enter" || e.key === " ") && setTargetId(m.id)}
                        style={{
                          padding: "12px 16px", fontSize: 15, lineHeight: "22px", cursor: out ? "default" : "pointer", whiteSpace: "pre-wrap", overflowWrap: "anywhere",
                          ...(out
                            ? { background: "linear-gradient(180deg,#5873B3,#4D67A5)", color: "#fff", boxShadow: "0 10px 20px -10px rgba(77,103,165,.8)", borderRadius: "20px 20px 6px 20px" }
                            : { background: "#DFFCF3", borderRadius: "20px 20px 20px 6px", outline: isTarget ? "2px solid #4D67A5" : undefined, outlineOffset: 2 }),
                        }}>
                        {m.text}
                      </div>
                      <div className="mt-1 flex items-center gap-3" style={{ justifyContent: out ? "flex-end" : "flex-start" }}>
                        <span className="mut text-xs">{clock(m.created_at)}</span>
                        {isTarget && (
                          <a href="#new-order" className="btn cta" style={{ height: 36, fontSize: 14 }}><Icon name="plus" size={18} /> Add to order</a>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>

              <div className="flex gap-2 overflow-x-auto border-t border-[rgba(2,31,40,.14)] px-6 pt-3">
                {quick.map((t) => (
                  <button key={t} type="button" className="chip" style={{ height: 28, border: "1px solid #6B7B81", background: "#fff", cursor: "pointer", fontWeight: 500 }} onClick={() => setDraft(t)}>
                    {t.length > 34 ? t.slice(0, 34) + "…" : t}
                  </button>
                ))}
              </div>
              <div className="flex items-end gap-3 px-6 pb-4 pt-3">
                <div className="flex-1">
                  <label className="sr" htmlFor="msg">Reply to {current.name}</label>
                  <textarea className="inp" id="msg" rows={2} style={{ resize: "none" }} disabled={!lastIncoming}
                    placeholder={lastIncoming ? "Write a reply" : "No customer message to reply to"} value={draft}
                    onChange={(e) => setDraft(e.target.value)}
                    onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendReply(); } }} />
                </div>
                <button type="button" className="btn p" style={{ height: 48 }} disabled={!lastIncoming || !draft.trim()} onClick={sendReply}>Send</button>
              </div>
            </>
          )}
        </section>

        {/* New order */}
        {current && target && o && (
          <aside id="new-order" aria-label="New order" className={`flex min-w-0 flex-[0_0_340px] flex-col gap-4 border-l border-[rgba(2,31,40,.14)] p-6 max-md:flex-[1_1_100%] ${mobileOpen ? "" : "max-md:hidden"}`}>
            <form className="flex flex-col gap-4" onSubmit={(e) => {
              e.preventDefault();
              if (!chosen || tooMany) return;
              act(async () => {
                await createOrder({ message_id: target.id, variant_id: chosen.id, quantity: qty, phone: o.phone, address: o.address });
                router.push("/orders");
              });
            }}>
              <div>
                <h2 className="h2">New order from chat</h2>
                <p className="mut mb-0 mt-0.5 text-[13px]">Filled in from {current.name.split(" ")[0]}&apos;s message</p>
              </div>
              <div><label className="lbl" htmlFor="oc">Customer</label><input className="inp" id="oc" value={target.customer_name} readOnly aria-readonly="true" /></div>
              <div><label className="lbl" htmlFor="op">Phone</label><input className="inp" id="op" type="tel" placeholder="03XX XXXXXXX" value={o.phone} onChange={(e) => edit({ phone: e.target.value })} /></div>
              <div>
                <label className="lbl" htmlFor="ov">Product and variant</label>
                <select className="inp" id="ov" value={o.variantId} onChange={(e) => edit({ variantId: Number(e.target.value) })} required>
                  {variants.length === 0 && <option value={0}>Add a product first</option>}
                  {variants.map((v) => (
                    <option key={v.id} value={v.id} disabled={v.stock === 0}>{v.product.title}: {label(v)} ({v.stock} in stock)</option>
                  ))}
                </select>
              </div>
              <div className="flex gap-3">
                <div className="flex-1"><label className="lbl" htmlFor="oq">Quantity</label><input className="inp" id="oq" type="number" min={1} value={o.qty} onChange={(e) => edit({ qty: Number(e.target.value) })} /></div>
                <div className="flex-1"><label className="lbl" htmlFor="or">Price (PKR)</label><input className="inp" id="or" value={chosen ? chosen.product.price.toLocaleString() : ""} readOnly aria-readonly="true" /></div>
              </div>
              <div><label className="lbl" htmlFor="oa">Delivery address</label><textarea className="inp" id="oa" rows={2} style={{ resize: "none" }} placeholder="Street, area, city" value={o.address} onChange={(e) => edit({ address: e.target.value })} /></div>
              <div className="rounded-lg bg-[#DFFCF3] px-4 py-3 text-sm">
                <div className="flex justify-between"><span>Cash on delivery</span><strong>{money(total)}</strong></div>
                <div className="mut mt-1 text-[13px]">
                  {!chosen ? "Pick a size or colour." : tooMany ? `Only ${chosen.stock} in stock.` : `${label(chosen)} stock goes from ${chosen.stock} to ${chosen.stock - qty}.`}
                </div>
              </div>
              <button className="btn cta" style={{ height: 48 }} disabled={!chosen || tooMany}>Create order</button>
            </form>
          </aside>
        )}
      </div>
    </Shell>
  );
}
